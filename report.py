"""Combine independently scored blind trials, including all failed generations."""
import argparse
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import mean, median

from benchmark import FLAGS, WEIGHTS
from validation import LEVELS, require


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def quality(review, missions_per_level):
    scores = review["scores"]
    require(scores.keys() == WEIGHTS.keys())
    require(all(type(n) in (float, int) and 0 <= n <= 5 for n in scores.values()),
            "Complete every blind score before generating the report.")
    ids = {level[0].upper() + str(i) for level in LEVELS for i in range(1, missions_per_level + 1)}
    flags = review["flags"]
    require(flags.keys() == set(FLAGS))
    require(all(set(values) <= ids and len(set(values)) == len(values) for values in flags.values()))
    return sum(weight * scores[key] for key, weight in WEIGHTS.items()) / 100


def scorecard(groups, destination):
    """Export scores and mission indices without publishing any generated text."""
    with destination.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["model", "prompt", "language", "effort", "players", "trial", "seconds",
                         "attempts", "known_tokens", "quality", *WEIGHTS, *FLAGS])
        for key, runs in sorted(groups.items()):
            for run in sorted(runs, key=lambda x: x["players"]):
                attempts = run["attempts"]
                review = run.get("review", {})
                writer.writerow([
                    *key, run["players"], run["id"], round(run["seconds"], 3),
                    " / ".join(a.get("error", "OK") for a in attempts),
                    sum(tokens(a["usage"]) for a in attempts if a["usage"]),
                    run.get("quality", ""), *(review.get("scores", {}).get(k) for k in WEIGHTS),
                    *(" ".join(review.get("flags", {}).get(k, [])) for k in FLAGS),
                ])


def tokens(usage):
    return usage["input_tokens"] + usage["output_tokens"]


def summarize(paths, destination=None):
    groups = defaultdict(list)
    for path in paths:
        for file in sorted((path / "runs").glob("*.json")):
            run = read(file)
            run["id"] = file.stem
            if run["valid"]:
                assessment = path / "assessment" / file.name
                review = read(assessment if assessment.exists() else path / "blind" / file.name)
                run["review"] = review
                run["quality"] = quality(review, run.get("missions_per_level", 2 * run["players"]))
                run["flags"] = Counter({k: len(v) for k, v in review["flags"].items()})
            groups[run["model"], run["prompt"], run["language"], run["effort"]].append(run)
    if destination:
        scorecard(groups, destination)
    for key, runs in sorted(groups.items()):
        valid = [r for r in runs if r["valid"]]
        first = sum(len(r["attempts"]) == 1 for r in valid)
        flags = sum((r["flags"] for r in valid), Counter())
        seconds = [r["seconds"] for r in runs]
        usage = [a["usage"] for r in runs for a in r["attempts"]]
        known = [tokens(u) for u in usage if u]
        print(*key, f'first {first}, valid {len(valid)}/{len(runs)}, median {median(seconds):.1f}s, '
              f'total {sum(seconds):.1f}s, tokens {sum(known)} ({len(known)}/{len(usage)} attempts)')
        if valid:
            print("  flags", dict(flags), "mean quality", round(mean(r["quality"] for r in valid), 3),
                  "DISQUALIFIED" if flags["unsafe"] else "")
        for r in sorted(runs, key=lambda x: x["players"]):
            print(" ", r["players"], r.get("quality", "failed"), r["seconds"],
                  [a.get("error", "OK") for a in r["attempts"]], dict(r.get("flags", {})))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs="+")
    parser.add_argument("--csv", type=Path, help="write anonymized scorecard")
    args = parser.parse_args()
    summarize(args.paths, args.csv)
