"""Opt-in Codex trials. Only run against the synthetic cases in this directory."""
import argparse
import difflib
import json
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


def snapshot(where, ref):
    # Keep candidate and reference files outside the writable fixture.
    for item in git("ls-tree", "-r", "--name-only", ref, "--", "skills/").decode().splitlines():
        if Path(item).parts[1] not in RULES:
            continue
        target = where / item
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git("show", f"{ref}:{item}"))
    if any(not (where / "skills" / name / "SKILL.md").is_file() for name in RULES):
        raise ValueError(f"Missing rule at {ref}")


def readings(events):
    """Count successful tool reads witnessed in command output, never self-reports."""
    reads = {}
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
        for rule in re.findall(r"^name: (rule-[a-z-]+)\s*$", output, re.M):
            if rule in RULES and "description:" in output:
                reads.setdefault(RULES[rule], seq)
    return reads, first_edit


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


def trial(case, arm, out, source, model):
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
               "-c", 'web_search="disabled"', "-c", 'model_reasoning_effort="low"']
        if arm in ("old", "visible"):
            cmd.extend(["--disable", "omit_skill_descriptions"])
        with (out / "events.jsonl").open("w") as stdout, (out / "stderr.log").open("w") as stderr:
            subprocess.run(cmd + [case["prompt"]], cwd=work, stdin=subprocess.DEVNULL,
                           stdout=stdout, stderr=stderr, check=True, timeout=150)
        events = [json.loads(line) for line in (out / "events.jsonl").read_text().splitlines()]
        if not events or events[-1]["type"] != "turn.completed":
            raise RuntimeError(f"Incomplete run. Check {out}")
        reads, first_edit = readings(events)
        after = files_in(work)
        changes = "".join(
            line for name in sorted(set(before) | set(after))
            for line in difflib.unified_diff(before.get(name, "").splitlines(True),
                                            after.get(name, "").splitlines(True), name, name)
        )
        answer = [e["item"]["text"] for e in events if e["type"] == "item.completed"
                  and e["item"].get("type") == "agent_message"]
        result = dict(case=case["id"], arm=arm, reads=reads, first_edit=first_edit,
                      answer=answer, diff=changes, usage=events[-1]["usage"])
        (out / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")
        print(out.name, "reads", list(reads), "changed" if changes else "unchanged", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--arm", choices=ARMS, required=True)
    parser.add_argument("--cases", nargs="+", choices=[c["id"] for c in CASES], required=True)
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--runs", type=int, choices=(1, 2, 3), default=1)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--execute", action="store_true", help="Use the signed-in account's quota")
    args = parser.parse_args()
    ref = git("rev-parse", "edb6594" if args.arm == "old" else "HEAD").decode().strip()
    if args.execute:
        version = subprocess.check_output(["codex", "--version"], text=True).strip()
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
                    print("dry run", out.name, args.model, ref[:7] if args.arm != "none" else "-")
                    continue
                out.mkdir(parents=True, exist_ok=False)
                meta = dict(version=version, model=args.model, arm=args.arm, case=name, scenario=case,
                            revision=ref if args.arm != "none" else None, rules=RULES)
                (out / "meta.json").write_text(json.dumps(meta, indent=2)+"\n")
                try:
                    trial(case, args.arm, out, source, args.model)
                except (subprocess.TimeoutExpired, subprocess.CalledProcessError, RuntimeError) as exc:
                    raise SystemExit(f"Incomplete trial ({type(exc).__name__}). Check {out}") from exc


if __name__ == "__main__":
    main()
