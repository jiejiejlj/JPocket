"""Offline checks for the trial instrumentation. No model or account required."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from claude_cases import case_files
from report import summarize
from run import CASES, HERE, ROOT, RULES, check_case, main, readings


class TrialTests(unittest.TestCase):
    def test_preview_uses_no_model_cli_and_writes_no_results(self):
        with tempfile.TemporaryDirectory() as dest:
            args = ["run.py", "--arm", "none", "--cases", "replay", "--output", dest]
            with patch.object(sys, "argv", args), patch("run.git", return_value=b"1234567"), \
                    patch("subprocess.run") as launch, patch("builtins.print") as display:
                main()
                launch.assert_not_called()
                self.assertEqual(display.call_args.args[0], "dry run")
            self.assertEqual(list(Path(dest).iterdir()), [])

    def test_report_excludes_partial_runs_and_separates_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for arm, status in (("none", "turn.completed"), ("default", "turn.completed"),
                                ("visible", "turn.failed")):
                out = root / arm
                out.mkdir()
                meta = dict(version="cli", model="test", rules=RULES, arm=arm, case="replay", revision=None)
                (out / "meta.json").write_text(json.dumps(meta))
                (out / "events.jsonl").write_text(json.dumps({"type": status}))
                (out / "result.json").write_text("{}")
            groups, incomplete = summarize([root, root])
            self.assertEqual(incomplete, [root.resolve() / "visible"])
            self.assertEqual(groups["cli", "test", "none", "-"], {"runs": 1})
            candidate = groups["cli", "test", "default", "-"]
            self.assertEqual(candidate[3, "yes", "trials"], 1)
            self.assertEqual(candidate[3, "yes", "observed"], 0)
            self.assertEqual(candidate[4, "no", "trials"], 1)
            self.assertEqual(candidate[4, "no", "observed"], 0)
            path = root / "default" / "meta.json"
            path.write_text(json.dumps(dict(json.loads(path.read_text()), scenario={"yes": []})))
            with self.assertRaisesRegex(ValueError, "Case changed"):
                summarize([root])

    def test_read_requires_successful_output(self):
        name = next(n for n, i in RULES.items() if i == 3)
        body = (ROOT / "skills" / name / "SKILL.md").read_text()
        def cmd(text, exit_code=0):
            return {"type": "item.completed", "item": {
                "type": "command_execution", "aggregated_output": text, "exit_code": exit_code}}
        events = [
            {"type": "item.completed", "item": {"type": "agent_message", "text": body}},
            cmd(f"skills/{name}/SKILL.md"),
            cmd(body, exit_code=1),
        ]
        self.assertEqual(readings(events), ({}, None))
        events += [cmd(body), {"type": "item.started", "item": {"type": "file_change"}}, cmd(body)]
        self.assertEqual(readings(events), ({3: 3}, 4))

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
