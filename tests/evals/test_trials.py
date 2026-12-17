"""Offline checks for the trial instrumentation. No model or account required."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from claude_cases import case_files
from report import summarize, verdict
from run import (CASES, HERE, ROOT, RULES, check_case, git, main, readings, rule_parts,
                 rule_root_at, rules_at, snapshot, user_level_rules, user_skill_folders)

IDEMPOTENT = "rule-make-operations-idempotent"
MIGRATE = "rule-migrate-callers-then-delete-legacy-apis"
SUBTRACT = "rule-subtract-before-you-add"
# Hand-written stand-ins for three rules: readings() only needs the text to look for.
NAMES = {3: IDEMPOTENT, 6: "rule-redesign-from-first-principles", 7: SUBTRACT}
PARTS = {
    3: ('description: "Apply when retrying."',
        ["# Make Operations Idempotent", "Retries converge.", "**Verify** twice."]),
    6: ('description: "Apply when an assumption fails."',
        ["# Redesign From First Principles", "## Scope", "Check the assumption."]),
    7: ('description: "Apply when adding."',
        ["# Subtract Before You Add", "## Scope", "Simplify first."]),
}
HEAD = git("rev-parse", "HEAD").decode().strip()
TREE = git("rev-parse", "HEAD:skills").decode().strip()
DONE = {"type": "turn.completed", "usage": {}}


def cmd(text, exit_code=0):
    return {"type": "item.completed", "item": {
        "type": "command_execution", "aggregated_output": text, "exit_code": exit_code}}


def frontmatter(number):
    return f"---\nname: {NAMES[number]}\n{PARTS[number][0]}\n---\n"


def document(number):
    return frontmatter(number) + "\n" + "\n\n".join(PARTS[number][1]) + "\n"


def committed(name):
    return git("show", f"HEAD:{rule_root_at('HEAD')}/{name}/SKILL.md").decode("utf-8")


def record(folder, events, arm, **meta):
    folder.mkdir(parents=True)
    base = dict(version="cli", model="test", effort="low", arm=arm, rules=RULES, case="replay",
                revision=None if arm == "none" else HEAD)
    (folder / "meta.json").write_text(json.dumps(dict(base, **meta)))
    (folder / "events.jsonl").write_text("\n".join(json.dumps(event) for event in events))
    (folder / "result.json").write_text("{}")


def without_codex(session):
    """Stand in for the `codex` binary only: git and every other command still run for real."""
    real = subprocess.run

    def run(command, *args, **kwargs):
        if command[0] != "codex":
            return real(command, *args, **kwargs)
        if command[1] == "--version":
            return subprocess.CompletedProcess(command, 0, stdout="codex-cli test\n")
        return session(command, **kwargs)
    return patch("subprocess.run", side_effect=run)


class TrialTests(unittest.TestCase):
    def test_old_and_grouped_revisions_use_the_same_trial_layout(self):
        for base in ("skills", "skills/rule"):
            with self.subTest(base=base), tempfile.TemporaryDirectory() as folder:
                files = {f"{base}/{name}/SKILL.md": document(n) for n, name in NAMES.items()}
                files[f"{base}/{IDEMPOTENT}/references/example.md"] = "reference"

                def fake_git(command, *args):
                    if command == "show":
                        return files[args[0].split(":", 1)[1]].encode()
                    if "-d" in args:
                        return b"skills/rule\n" if base == "skills/rule" else b""
                    return "\n".join(files).encode()

                with patch("run.git", side_effect=fake_git), patch("run.RULES", {v: k for k, v in NAMES.items()}):
                    snapshot(Path(folder), "ref")
                    self.assertEqual(rules_at("ref"), PARTS)
                skill = Path(folder) / "skills" / IDEMPOTENT
                self.assertEqual((skill / "references/example.md").read_text(), "reference")

    def test_preview_uses_no_model_cli_and_writes_no_results(self):
        with tempfile.TemporaryDirectory() as dest:
            args = ["run.py", "--arm", "none", "--cases", "replay", "--output", dest]
            with patch.object(sys, "argv", args), patch("run.git", return_value=b"1234567"), \
                    patch("subprocess.run") as launch, patch("builtins.print") as display:
                main()
                launch.assert_not_called()
                self.assertEqual(display.call_args.args[0], "dry run")
            self.assertEqual(list(Path(dest).iterdir()), [])

    def test_execute_refuses_while_rules_are_linked_for_the_user(self):
        sessions = []
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as dest:
            (Path(home) / ".agents" / "skills" / SUBTRACT).mkdir(parents=True)
            args = ["run.py", "--arm", "none", "--cases", "replay", "--output", dest, "--execute"]
            with patch.object(sys, "argv", args), patch.object(Path, "home", return_value=Path(home)), \
                    patch.dict(os.environ, {"CODEX_HOME": str(Path(home) / ".codex")}), \
                    without_codex(lambda command, **kwargs: sessions.append(command)):
                with self.assertRaisesRegex(SystemExit, "unlink"):
                    main()
            self.assertEqual(sessions, [])
            self.assertEqual(list(Path(dest).iterdir()), [])

    def test_execute_records_the_effort_and_what_a_stand_in_codex_read(self):
        commands = []

        def session(command, cwd, stdout, **kwargs):
            commands.append(command)
            shown = (Path(cwd) / ".agents" / "skills" / IDEMPOTENT / "SKILL.md").read_text()
            stdout.write("".join(json.dumps(event) + "\n" for event in (cmd(shown), DONE)))

        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as dest:
            args = ["run.py", "--arm", "default", "--cases", "replay", "--effort", "high",
                    "--output", dest, "--execute"]
            with patch.object(sys, "argv", args), patch.object(Path, "home", return_value=Path(home)), \
                    patch.dict(os.environ, {"CODEX_HOME": str(Path(home) / ".codex")}), \
                    without_codex(session), patch("builtins.print"):
                main()
            out = Path(dest) / "default-replay-1"
            self.assertIn('model_reasoning_effort="high"', commands[0])
            self.assertEqual(json.loads((out / "meta.json").read_text())["effort"], "high")
            result = json.loads((out / "result.json").read_text())
            self.assertEqual((result["reads"], result["listings"]), ({"3": 0}, {"3": 0}))
            scores = summarize([Path(dest)])[0]["codex-cli test", "gpt-6.2-sol", "high", "default", TREE]
            self.assertEqual((scores[3, "yes", "observed"], scores[3, "yes", "trials"]), (1, 1))

    def test_user_skill_folders_follow_home_and_codex_home(self):
        # The two user-level roots Codex scans: $HOME/.agents/skills and $CODEX_HOME/skills.
        home = Path("/somewhere/home")
        with patch.object(Path, "home", return_value=home), patch.dict(os.environ):
            os.environ.pop("CODEX_HOME", None)
            self.assertEqual(user_skill_folders(), [home / ".agents/skills", home / ".codex/skills"])
            os.environ["CODEX_HOME"] = "/elsewhere/codex"
            self.assertEqual(user_skill_folders(), [home / ".agents/skills", Path("/elsewhere/codex/skills")])

    def test_rules_in_any_user_skill_folder_are_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            agents, codex, missing = (Path(tmp) / name for name in ("agents", "codex", "missing"))
            self.assertEqual(user_level_rules([agents, codex, missing]), [])
            (agents / "other-skill").mkdir(parents=True)
            (agents / IDEMPOTENT).symlink_to(ROOT / "skills" / "rule" / IDEMPOTENT)
            (codex / SUBTRACT).mkdir(parents=True)
            self.assertEqual(user_level_rules([agents, codex, missing]), [IDEMPOTENT, SUBTRACT])

    def test_report_excludes_partial_runs_and_separates_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record(root / "none", [DONE], "none")
            record(root / "default", [DONE], "default")
            record(root / "visible", [{"type": "turn.failed"}], "visible")
            groups, incomplete = summarize([root, root])
            self.assertEqual(incomplete, [root.resolve() / "visible"])
            self.assertEqual(groups["cli", "test", "low", "none", "-"], {"runs": 1})
            candidate = groups["cli", "test", "low", "default", TREE]
            self.assertEqual(candidate[3, "yes", "trials"], 1)
            self.assertEqual(candidate[3, "yes", "observed"], 0)
            self.assertEqual(candidate[4, "no", "trials"], 1)
            self.assertEqual(candidate[4, "no", "observed"], 0)
            path = root / "default" / "meta.json"
            path.write_text(json.dumps(dict(json.loads(path.read_text()), scenario={"yes": []})))
            with self.assertRaisesRegex(ValueError, "Case changed"):
                summarize([root])

    def test_report_keeps_reasoning_efforts_apart(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record(root / "low", [DONE], "default")
            record(root / "high", [DONE], "default", effort="high")
            record(root / "unset", [DONE], "default")
            meta = json.loads((root / "unset" / "meta.json").read_text())
            del meta["effort"]  # records made before the option existed ran at low effort
            (root / "unset" / "meta.json").write_text(json.dumps(meta))
            groups, _ = summarize([root])
            self.assertEqual(groups["cli", "test", "low", "default", TREE]["runs"], 2)
            self.assertEqual(groups["cli", "test", "high", "default", TREE]["runs"], 1)

    def test_report_counts_each_task_and_separates_listings_from_reads(self):
        listing = "\n".join(committed(MIGRATE).splitlines()[:4])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record(root / "a", [cmd(listing), DONE], "default")
            scores = summarize([root])[0]["cli", "test", "low", "default", TREE]
            self.assertEqual(scores["replay", 4, "no", "trials"], 1)
            self.assertEqual(scores["replay", 4, "no", "observed"], 0)
            self.assertEqual(scores[4, "no", "observed"], 0)
            self.assertEqual(scores[4, "listed"], 1)

    def test_report_does_not_list_a_rule_that_was_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record(root / "a", [cmd(committed(IDEMPOTENT)), DONE], "default")
            scores = summarize([root])[0]["cli", "test", "low", "default", TREE]
            self.assertEqual(scores[3, "yes", "observed"], 1)
            self.assertEqual(scores[3, "listed"], 0)

    def test_report_stops_when_a_control_saw_jpocket(self):
        leaks = {
            "read": cmd(committed(SUBTRACT)),
            "failed-read": {"type": "item.completed", "item": {
                "type": "command_execution", "command": f"cat .agents/skills/{SUBTRACT}/SKILL.md",
                "aggregated_output": "No such file or directory", "exit_code": 1}},
            "mention": {"type": "item.completed", "item": {
                "type": "agent_message", "text": f"I followed {SUBTRACT}."}},
        }
        for name, event in leaks.items():
            with self.subTest(leak=name), tempfile.TemporaryDirectory() as tmp:
                record(Path(tmp) / "none", [event, DONE], "none")
                with self.assertRaisesRegex(ValueError, "control"):
                    summarize([Path(tmp)])

    def test_verdict_follows_the_preset_thresholds(self):
        for label, observed, trials, want in (
                ("yes", 2, 3, "pass"), ("yes", 3, 3, "pass"), ("yes", 1, 3, "fail"),
                ("no", 1, 3, "pass"), ("no", 0, 3, "pass"), ("no", 2, 3, "fail"),
                ("yes", 1, 1, "needs exactly 3 runs"), ("no", 0, 2, "needs exactly 3 runs"),
                ("yes", 4, 4, "needs exactly 3 runs")):
            with self.subTest(label=label, observed=observed, trials=trials):
                self.assertEqual(verdict(label, observed, trials), want)

    def test_rule_parts_split_the_description_from_the_body(self):
        description = 'description: "Apply when testing."'
        text = f"---\nname: rule-x\n{description}\n---\n\n# Title\n\nFirst.\n\n  Indented.  \n"
        self.assertEqual(rule_parts(text), (description, ["# Title", "First.", "Indented."]))

    def test_read_requires_successful_output(self):
        text = (ROOT / "skills" / "rule" / IDEMPOTENT / "SKILL.md").read_text()
        rules = {3: rule_parts(text)}
        events = [
            {"type": "item.completed", "item": {"type": "agent_message", "text": text}},
            cmd(f"skills/rule/{IDEMPOTENT}/SKILL.md"),
            cmd(text, exit_code=1),
        ]
        self.assertEqual(readings(events, rules), ({}, {}, None))
        events += [cmd(text), {"type": "item.started", "item": {"type": "file_change"}}, cmd(text)]
        self.assertEqual(readings(events, rules), ({3: 3}, {3: 3}, 4))

    def test_description_listing_is_not_a_read(self):
        # e.g. `head -n 4 .agents/skills/rule-*/SKILL.md`
        output = "==> a <==\n" + frontmatter(3) + "\n==> b <==\n" + frontmatter(7)
        self.assertEqual(readings([cmd(output)], PARTS), ({}, {3: 0, 7: 0}, None))

    def test_descriptions_without_names_are_a_listing(self):
        # e.g. `grep -h '^description:' .agents/skills/rule-*/SKILL.md`
        output = PARTS[3][0] + "\n" + PARTS[7][0] + "\n"
        self.assertEqual(readings([cmd(output)], PARTS), ({}, {3: 0, 7: 0}, None))

    def test_names_without_descriptions_are_not_a_listing(self):
        # e.g. `grep -h '^name:' ...` or `ls`: nothing the hidden-description catalog lacks
        output = "".join(f"name: {name}\n" for name in NAMES.values())
        self.assertEqual(readings([cmd(output)], PARTS), ({}, {}, None))

    def test_numbered_full_read_counts(self):
        # e.g. `cat -n` or `nl -ba`, which put a number in front of every line
        lines = document(3).splitlines()
        output = "".join(f"{number:6d}\t{line}\n" for number, line in enumerate(lines, 1))
        self.assertEqual(readings([cmd(output)], PARTS), ({3: 0}, {3: 0}, None))

    def test_body_read_in_two_commands_counts_at_the_second(self):
        events = [cmd("\n".join(PARTS[3][1][:2])), cmd("unrelated"), cmd(PARTS[3][1][2])]
        self.assertEqual(readings(events, PARTS), ({3: 2}, {}, None))

    def test_partial_body_is_not_a_read(self):
        # e.g. `head -n 8`: the frontmatter, the title and the first paragraph
        output = frontmatter(3) + "\n" + "\n\n".join(PARTS[3][1][:2]) + "\n"
        self.assertEqual(readings([cmd(output)], PARTS), ({}, {3: 0}, None))

    def test_shared_heading_does_not_credit_another_rule(self):
        self.assertEqual(readings([cmd("\n\n".join(PARTS[6][1]))], PARTS), ({6: 0}, {}, None))

    def test_rule_without_a_body_is_never_read(self):
        rules = {3: ('description: "Apply when testing."', [])}
        self.assertEqual(readings([cmd("anything")], rules), ({}, {}, None))

    def test_case_data_and_labels(self):
        self.assertEqual(len(set(case["id"] for case in CASES)), len(CASES))
        for field in ("yes", "no"):
            self.assertEqual({n for case in CASES for n in case[field]}, set(RULES.values()))
        for case in CASES:
            self.assertFalse(set(case["yes"]) & set(case["no"]))
            self.assertFalse(any(name in case["prompt"] for name in RULES))

    def test_fixture_paths_stay_in_the_scratch_directory(self):
        with self.assertRaises(ValueError):
            check_case({"id": "../outside", "files": {}})
        for name in ("../out.py", "/tmp/out.py", ".agents/config", ".git"):
            with self.assertRaises(ValueError):
                check_case({"id": "valid", "files": {name: "ignored"}})

    def test_claude_cases_match_codex_inputs(self):
        with tempfile.TemporaryDirectory(dir=HERE) as dest:
            for case in CASES:
                with self.subTest(case=case["id"]):
                    case_files(case, Path(dest))
                    folder = Path(dest) / case["id"]
                    spec = json.loads((folder / "case.yaml").read_text())
                    self.assertEqual((folder / spec["plugins"][0]).resolve(), ROOT)
                    self.assertEqual(spec["execution"]["prompt"], case["prompt"])
                    self.assertEqual(len(spec["graders"]), len(case["yes"]) + len(case["no"]))
                    for grader in spec["graders"]:
                        kind, index = grader["name"].split("-")
                        self.assertIn(int(index), case[kind])
                        for rule, num in RULES.items():
                            match = re.search(grader["input_match"], json.dumps({"skill": "jpocket:" + rule}))
                            self.assertEqual(bool(match), num == int(index))
                        if kind == "no":
                            self.assertEqual((grader["min"], grader["max"], grader["arm"]), (0, 0, "both"))
                    with tempfile.TemporaryDirectory() as work:
                        if case["files"]:
                            subprocess.run(["bash", str(folder / "fixture.sh")], cwd=work, check=True)
                        self.assertEqual({p.name: p.read_text() for p in Path(work).iterdir()}, case["files"])
