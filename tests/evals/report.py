"""Summarize local Codex trials without starting a model or printing transcripts."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path

from run import CASES, RULES, git, readings


@lru_cache(maxsize=None)
def skill_tree(revision):
    """Group documentation-only commits when they shipped identical skills."""
    if not revision:
        return "-"
    return git("rev-parse", "--verify", "--end-of-options", revision + ":skills").decode().strip()


def summarize(roots):
    cases = {case["id"]: case for case in CASES}
    counts = defaultdict(Counter)
    incomplete = []
    trials = {path.parent for root in roots for path in root.resolve().rglob("meta.json")}
    for folder in sorted(trials):
        meta = json.loads((folder / "meta.json").read_text())
        if "rules" not in meta:
            continue
        if not (folder / "result.json").exists() or not (folder / "events.jsonl").exists():
            incomplete.append(folder)
            continue
        events = [json.loads(line) for line in (folder / "events.jsonl").read_text().splitlines()]
        if not events or events[-1]["type"] != "turn.completed":
            incomplete.append(folder)
            continue
        case = cases[meta["case"]]
        if "scenario" in meta and meta["scenario"] != case:
            raise ValueError(f"Case changed: {folder}")
        if meta["rules"] != RULES:
            raise ValueError(f"Rule numbering changed: {folder}")
        reads, _ = readings(events)
        group = (meta["version"], meta["model"], meta["arm"], skill_tree(meta["revision"]))
        scores = counts[group]
        scores["runs"] += 1
        if meta["arm"] == "none":
            if reads:
                raise ValueError(f"JPocket detected in a control: {folder}")
            continue
        for label in ("yes", "no"):
            for rule in case[label]:
                scores[rule, label, "observed"] += int(rule in reads)
                scores[rule, label, "trials"] += 1
    return counts, incomplete


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", type=Path, nargs="+")
    args = parser.parse_args()
    groups, failed = summarize(args.roots)
    for (version, model, arm, revision), scores in sorted(groups.items()):
        print(version, model, arm, "skills", revision[:7], "completed", scores["runs"])
        if arm == "none":
            continue
        print("  rule  positive reads  negative reads")
        for n in RULES.values():
            row = []
            for label in ("yes", "no"):
                total = scores[n, label, "trials"]
                row.append(f"{scores[n, label, 'observed']}/{total}" if total else "-")
            print(f"{n:6d} {row[0]:>15} {row[1]:>15}")
    print("Incomplete, excluded:", len(failed))
    for folder in failed:
        print(" ", folder.parent.name, folder.name)
    if not groups:
        raise SystemExit("No completed Codex trials.")


if __name__ == "__main__":
    main()
