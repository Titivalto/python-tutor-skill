"""Measure static skill text with o200k_base and first-run Codex usage by arm."""

import argparse
from summarize_benchmark import read_rows
from collections import defaultdict
import json
from pathlib import Path
from statistics import median
from itertools import combinations


def metadata_text(skill):
    import yaml
    front = yaml.safe_load(skill.split("---", 2)[1])
    return front["name"] + "\n" + front["description"]


def static(root):
    import tiktoken
    enc = tiktoken.get_encoding("o200k_base")
    paths = [root / "SKILL.md", *sorted((root / "references").glob("*.md"))]
    result = {}
    for path in paths:
        data = path.read_bytes()
        result[path.relative_to(root).as_posix()] = {"bytes": len(data), "tokens": len(enc.encode(data.decode("utf-8")))}
    doc = paths[0].read_text(encoding="utf-8")
    return {"discovery_tokens": len(enc.encode(metadata_text(doc))), "files": result,
            "guide_and_references_tokens": sum(x["tokens"] for x in result.values())}


def usage(rows):
    arms = defaultdict(dict)
    for r in rows:
        if r["status"] == "ok" and r["repeat"] == 1:
            u = r["usage"]
            if "inputTokens" not in u:
                continue
            arms[r["arm"]][r["case"]] = {
                "input": u["inputTokens"], "cached": u.get("cachedInputTokens", 0),
                "uncached": u["inputTokens"] - u.get("cachedInputTokens", 0),
                "output": u["outputTokens"], "reads": len(r["reads"])}
    result = {}
    for arm, cases in arms.items():
        result[arm] = {"n": len(cases), "median": {k: median(v[k] for v in cases.values()) for k in next(iter(cases.values()))}}
    for a, b in combinations(sorted(arms), 2):
        common = sorted(arms[a].keys() & arms[b].keys())
        if common:
            result[f"{b}-minus-{a}-paired"] = {"n": len(common), "median": {
                k: median(arms[b][s][k] - arms[a][s][k] for s in common)
                for k in next(iter(arms[a].values()))}}
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--skill", action="append", required=True, metavar="LABEL=DIR")
    p.add_argument("--observations", type=Path)
    args = p.parse_args()
    report = {"encoding": "o200k_base", "skills": {}}
    for spec in args.skill:
        label, path = spec.split("=", 1)
        report["skills"][label] = static(Path(path))
    if args.observations:
        rows = read_rows(args.observations)
        report["usage"] = usage(rows)
    print(json.dumps(report, ensure_ascii=False, indent=2))
