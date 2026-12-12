"""Summarize local Codex trials without starting a model or printing transcripts."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path

from run import CASES, RULES, git, readings, rules_at


@lru_cache(maxsize=None)
def skill_tree(revision):
    """Group documentation-only commits when they shipped identical skills."""
    if not revision:
        return "-"
    return git("rev-parse", "--verify", "--end-of-options", revision + ":skills").decode().strip()


@lru_cache(maxsize=None)
def rule_text(revision):
    """Each rule's description and body as the trial's revision shipped them."""
    return rules_at(revision)


def verdict(label, observed, trials):
    """The preset standard: of 3 runs, at least 2 reads when expected and at most 1 otherwise."""
    if trials != 3:
        return "needs exactly 3 runs"
    return "pass" if (observed >= 2 if label == "yes" else observed <= 1) else "fail"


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
        transcript = (folder / "events.jsonl").read_text()
        events = [json.loads(line) for line in transcript.splitlines()]
        if not events or events[-1]["type"] != "turn.completed":
            incomplete.append(folder)
            continue
        case = cases[meta["case"]]
        if "scenario" in meta and meta["scenario"] != case:
            raise ValueError(f"Case changed: {folder}")
        if meta["rules"] != RULES:
            raise ValueError(f"Rule numbering changed: {folder}")
        # Records made before --effort existed all ran at low effort.
        group = (meta["version"], meta["model"], meta.get("effort", "low"), meta["arm"],
                 skill_tree(meta["revision"]))
        scores = counts[group]
        scores["runs"] += 1
        if meta["arm"] == "none":
            # A control was given no rule, so a rule's name anywhere in its record is a leak.
            if any(name in transcript for name in RULES):
                raise ValueError(f"JPocket detected in a control: {folder}")
            continue
        reads, listings, _ = readings(events, rule_text(meta["revision"]))
        for rule in set(listings) - set(reads):
            scores[rule, "listed"] += 1
        for label in ("yes", "no"):
            for rule in case[label]:
                for key in ((rule, label), (case["id"], rule, label)):
                    scores[key + ("observed",)] += int(rule in reads)
                    scores[key + ("trials",)] += 1
    return counts, incomplete


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", type=Path, nargs="+")
    args = parser.parse_args()
    groups, failed = summarize(args.roots)
    for (version, model, effort, arm, revision), scores in sorted(groups.items()):
        print(version, model, effort, arm, "skills", revision[:7], "completed", scores["runs"])
        if arm == "none":
            continue
        print("  rule  positive reads  negative reads  listed only")
        for n in RULES.values():
            row = []
            for label in ("yes", "no"):
                total = scores[n, label, "trials"]
                row.append(f"{scores[n, label, 'observed']}/{total}" if total else "-")
            print(f"{n:6d} {row[0]:>15} {row[1]:>15} {scores[n, 'listed']:>12}")
        print("  by task, against the preset standard")
        for case in CASES:
            for label in ("yes", "no"):
                for n in case[label]:
                    total = scores[case["id"], n, label, "trials"]
                    if total:
                        observed = scores[case["id"], n, label, "observed"]
                        print(f"    {case['id']:<12} rule {n} {label:<3} {observed}/{total}  "
                              f"{verdict(label, observed, total)}")
    print("Incomplete, excluded:", len(failed))
    for folder in failed:
        print(" ", folder.parent.name, folder.name)
    if not groups:
        raise SystemExit("No completed Codex trials.")


if __name__ == "__main__":
    main()
