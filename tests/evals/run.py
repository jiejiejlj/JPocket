"""Opt-in Codex trials. Only run against the synthetic cases in this directory."""
import argparse
import difflib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
RULES = {
    "rule-encode-lessons-in-structure": 1,
    "rule-exhaust-the-design-space": 2,
    "rule-make-operations-idempotent": 3,
    "rule-migrate-callers-then-delete-legacy-apis": 4,
    "rule-model-the-domain": 5,
    "rule-redesign-from-first-principles": 6,
    "rule-subtract-before-you-add": 7,
}
ARMS = ("none", "default", "old", "visible")


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def rule_dirs_at(ref):
    """Resolve rules by their stable names across flat, grouped and domain layouts."""
    dirs = {}
    for item in git("ls-tree", "-r", "-z", "--name-only", ref, "--", "skills/").decode().split("\0"):
        path = Path(item)
        if path.name == "SKILL.md" and path.parent.name in RULES:
            dirs[path.parent.name] = path.parent.as_posix()
    if set(dirs) != set(RULES):
        raise ValueError(f"Missing rule at {ref}")
    return dirs


def snapshot(where, ref):
    # Keep candidate and reference files outside the writable fixture.
    for name, folder in rule_dirs_at(ref).items():
        for item in git("ls-tree", "-r", "-z", "--name-only", ref, "--", folder + "/").decode().split("\0"):
            if not item:
                continue
            target = where / "skills" / name / Path(item).relative_to(folder)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git("show", f"{ref}:{item}"))


def rule_parts(text):
    """Split a SKILL.md into its description line and the non-empty lines of its body."""
    lines = text.splitlines()
    end = lines.index("---", 1)
    description = next(line.strip() for line in lines[1:end] if line.startswith("description:"))
    return description, [line.strip() for line in lines[end + 1:] if line.strip()]


def rules_at(ref):
    dirs = rule_dirs_at(ref)
    return {number: rule_parts(git("show", f"{ref}:{dirs[name]}/SKILL.md").decode("utf-8"))
            for name, number in RULES.items()}


def user_skill_folders():
    """Where Codex finds a user's own skills. --ignore-user-config skips config.toml, not these."""
    codex_home = os.environ.get("CODEX_HOME") or Path.home() / ".codex"
    return [Path.home() / ".agents" / "skills", Path(codex_home) / "skills"]


def user_level_rules(folders):
    return sorted({p.name for folder in folders for p in folder.glob("rule-*")})


def readings(events, rules):
    """Witness what successful commands showed the agent, never self-reports.

    A rule is read once every line of its body has been shown, in one command or several.
    Its description line alone is a listing: the agent saw when the rule applies, not what it says.
    """
    seen = {number: set() for number in rules}
    reads, listings = {}, {}
    first_edit = None
    for seq, event in enumerate(events):
        item = event.get("item", {})
        if item.get("type") == "file_change" and first_edit is None:
            first_edit = seq
        if event.get("type") != "item.completed" or item.get("type") != "command_execution":
            continue
        if item.get("exit_code") != 0:
            continue
        output = item.get("aggregated_output", "")
        for number, (description, body) in rules.items():
            if description in output:
                listings.setdefault(number, seq)
            seen[number].update(index for index, line in enumerate(body) if line in output)
            if body and len(seen[number]) == len(body):
                reads.setdefault(number, seq)
    return reads, listings, first_edit


def files_in(work):
    paths = {}
    for p in work.rglob("*"):
        rel = p.relative_to(work)
        if rel.parts[0] in (".agents", ".git") or "__pycache__" in rel.parts:
            continue
        if not p.is_symlink() and p.is_file() and p.stat().st_size < 100_000:
            paths[str(rel)] = p.read_text(encoding="utf-8", errors="replace")
    return paths


def check_case(case):
    if not re.fullmatch(r"[a-z0-9-]+", case["id"]):
        raise ValueError("Invalid case directory")
    for name in case["files"]:
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", name):
            raise ValueError(f"Invalid fixture filename: {name!r}")


def trial(case, arm, out, source, model, effort, rules):
    check_case(case)
    with tempfile.TemporaryDirectory(prefix="jpocket-case-") as folder:
        work = Path(folder)
        if arm != "none":
            (work / ".agents").mkdir()
            (work / ".agents/skills").symlink_to(source / "skills", target_is_directory=True)
        before = case["files"]
        for filename, text in before.items():
            (work / filename).write_text(text, encoding="utf-8")
        cmd = ["codex", "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check",
               "--json", "--color", "never", "-s", "workspace-write", "--model", model,
               "--disable", "apps", "--disable", "remote_plugin", "--disable", "hooks",
               "-c", 'web_search="disabled"', "-c", f'model_reasoning_effort="{effort}"']
        if arm in ("old", "visible"):
            cmd.extend(["--disable", "omit_skill_descriptions"])
        with (out / "events.jsonl").open("w") as stdout, (out / "stderr.log").open("w") as stderr:
            subprocess.run(cmd + [case["prompt"]], cwd=work, stdin=subprocess.DEVNULL,
                           stdout=stdout, stderr=stderr, check=True, timeout=150)
        events = [json.loads(line) for line in (out / "events.jsonl").read_text().splitlines()]
        if not events or events[-1]["type"] != "turn.completed":
            raise RuntimeError(f"Incomplete run. Check {out}")
        reads, listings, first_edit = readings(events, rules)
        after = files_in(work)
        changes = "".join(
            line for name in sorted(set(before) | set(after))
            for line in difflib.unified_diff(before.get(name, "").splitlines(True),
                                            after.get(name, "").splitlines(True), name, name)
        )
        answer = [e["item"]["text"] for e in events if e["type"] == "item.completed"
                  and e["item"].get("type") == "agent_message"]
        result = dict(case=case["id"], arm=arm, reads=reads, listings=listings,
                      first_edit=first_edit, answer=answer, diff=changes, usage=events[-1]["usage"])
        (out / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")
        print(out.name, "reads", list(reads), "listed only", sorted(set(listings) - set(reads)),
              "changed" if changes else "unchanged", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--arm", choices=ARMS, required=True)
    parser.add_argument("--cases", nargs="+", choices=[c["id"] for c in CASES], required=True)
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--effort", choices=("low", "medium", "high"), default="low",
                        help="Codex reasoning effort. Runs at different efforts are reported apart")
    parser.add_argument("--runs", type=int, choices=(1, 2, 3), default=1)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--execute", action="store_true", help="Use the signed-in account's quota")
    args = parser.parse_args()
    ref = git("rev-parse", "edb6594" if args.arm == "old" else "HEAD").decode().strip()
    if args.execute:
        leaked = user_level_rules(user_skill_folders())
        if leaked:
            raise SystemExit("JPocket rules in the user's skill folders would load in every arm. "
                             "Remove them first (`python3 scripts/jpocket.py unlink` removes links): "
                             + ", ".join(leaked))
        version = subprocess.check_output(["codex", "--version"], text=True).strip()
        rules = rules_at(ref)
    with tempfile.TemporaryDirectory(prefix="jpocket-source-") as tmp:
        source = Path(tmp)
        if args.arm != "none":
            snapshot(source, ref)
        for index in range(1, args.runs + 1):
            for name in args.cases:
                case = next(c for c in CASES if c["id"] == name)
                check_case(case)
                out = args.output / f"{args.arm}-{name}-{index}"
                if not args.execute:
                    print("dry run", out.name, args.model, args.effort,
                          ref[:7] if args.arm != "none" else "-")
                    continue
                out.mkdir(parents=True, exist_ok=False)
                meta = dict(version=version, model=args.model, effort=args.effort, arm=args.arm,
                            case=name, scenario=case,
                            revision=ref if args.arm != "none" else None, rules=RULES)
                (out / "meta.json").write_text(json.dumps(meta, indent=2)+"\n")
                try:
                    trial(case, args.arm, out, source, args.model, args.effort, rules)
                except (subprocess.TimeoutExpired, subprocess.CalledProcessError, RuntimeError) as exc:
                    raise SystemExit(f"Incomplete trial ({type(exc).__name__}). Check {out}") from exc


if __name__ == "__main__":
    main()
