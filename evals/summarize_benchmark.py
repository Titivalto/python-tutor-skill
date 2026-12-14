"""Summarize the two-criterion benchmark, keeping first runs and repetitions separate."""

import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path


def read_rows(path):
    with path.open(encoding="utf-8") as rows:
        return [json.loads(line) for line in rows if line.strip()]


def key(row):
    return row["arm"], row["case"], row["repeat"]


def group(case, repeat):
    if int(case) > 42:
        return "transfer_first" if repeat == 1 else "transfer_repetitions"
    if repeat > 1:
        return "repetitions"
    return "historical_34" if int(case) <= 34 else "additional_8"


def summarize(observations, scores, jobs=None):
    source = {key(r): r for r in observations}
    votes = {key(r): r for r in scores if r["status"] == "ok"}
    if (len(source) != len(observations) or len(votes) != sum(r["status"] == "ok" for r in scores)
            or votes.keys() - source.keys()):
        raise ValueError("Duplicate or unpaired benchmark cells")
    if jobs is not None:
        schedule = {tuple(x) for x in jobs}
        if len(schedule) != len(jobs) or schedule != source.keys():
            raise ValueError("Observations do not match scheduled cells")
    elif len({frozenset((c, r) for a, c, r in source if a == arm) for arm, _, _ in source}) != 1:
        raise ValueError("Unequal panels without schedule")
    if any(len(r["scores"]) != 2 or any(type(v) is not int or v not in (0, 1)
                                       for v in r["scores"]) or source[k]["status"] != "ok"
           for k, r in votes.items()):
        raise ValueError("Invalid ballot")
    arms = {}
    for (arm, case, repeat), row in sorted(source.items()):
        groups = arms.setdefault(arm, {})
        totals = groups.setdefault(group(case, repeat), {
            "scheduled": 0, "judged": 0, "full_pass": 0, "criteria_met": 0,
            "incomplete": [], "failed_criteria": []})
        totals["scheduled"] += 1
        entry = votes.get((arm, case, repeat))
        if row["status"] != "ok" or entry is None:
            totals["incomplete"].append([case, repeat])
            continue
        a, b = entry["scores"]
        totals["judged"] += 1
        totals["full_pass"] += int(bool(a and b))
        totals["criteria_met"] += a + b
        if not (a and b):
            totals["failed_criteria"].append([case, repeat, [i for i, v in enumerate((a, b), 1) if not v]])
    paired = {}
    for a, b in combinations(sorted(arms), 2):
        table = {}
        for arm, case, repeat in sorted(votes):
            if arm != b or repeat != 1 or (a, case, 1) not in votes:
                continue
            final = all(votes[b, case, 1]["scores"])
            previous = all(votes[a, case, 1]["scores"])
            counts = table.setdefault(group(case, repeat), Counter())
            outcomes = {(True, True): "both_pass", (True, False): f"{b}_only",
                        (False, True): f"{a}_only", (False, False): "both_incomplete"}
            counts[outcomes[final, previous]] += 1
        paired[f"{b}-vs-{a}"] = table
    if len(paired) == 1:
        paired = next(iter(paired.values()))
    return {"conversations": len(source), "completed_turns": sum(len(r["answers"]) for r in observations),
            "graded_conversations": len(votes), "arms": arms, "paired_full_pass": paired}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--observations", type=Path, required=True)
    p.add_argument("--scores", type=Path, required=True)
    p.add_argument("--manifest", type=Path, help="Defaults to manifest.json next to observations")
    args = p.parse_args()
    plan = args.manifest or args.observations.with_name("manifest.json")
    jobs = json.loads(plan.read_text(encoding="utf-8"))["jobs"]
    print(json.dumps(summarize(read_rows(args.observations), read_rows(args.scores), jobs),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
