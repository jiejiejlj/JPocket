"""Build a Claude Code eval suite from the same prompts. Never invokes a model."""
import json
from pathlib import Path
import shlex
import tempfile

from run import CASES, HERE, RULES, ROOT, check_case


def case_files(case, dest):
    check_case(case)
    path = dest / case["id"]
    path.mkdir()
    graders = []
    for rule, number in RULES.items():
        for label in ("yes", "no"):
            if number not in case[label]:
                continue
            grader = {
                "type": "tool_used", "tool": "Skill", "name": f"{label}-{number}",
                "input_match": rf'"skill"\s*:\s*"(?:jpocket:)?{rule}"',
            }
            if label == "no":
                grader.update(min=0, max=0, arm="both")
            graders.append(grader)
    spec = {
        "schema_version": "1.1", "name": case["id"], "expected_outcome": case["check"],
        "plugins": [str(Path(*([".."] * len(path.relative_to(ROOT).parts))))],
        "execution": {"prompt": case["prompt"], "allowed_tools": ["Read", "Glob", "Grep", "Skill", "Edit", "Write"]},
        "graders": graders,
    }
    if case["files"]:
        spec["context"] = {"scaffold_script": "fixture.sh"}
        lines = ["#!/bin/bash", "set -eu"]
        for filename, content in case["files"].items():
            lines.append(f"printf '%s' {shlex.quote(content)} > {shlex.quote(filename)}")
        (path / "fixture.sh").write_text("\n".join(lines)+"\n")
    # JSON is valid YAML and preserves regex escapes and prompt text.
    (path / "case.yaml").write_text(json.dumps(spec, ensure_ascii=False, indent=2)+"\n")


if __name__ == "__main__":
    parent = HERE / "runs"
    parent.mkdir(exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="claude-", dir=parent))
    for case in CASES:
        case_files(case, dest)
    print(dest.relative_to(ROOT))
