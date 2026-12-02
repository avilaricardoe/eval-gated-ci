#!/usr/bin/env python3
"""Compare an eval score against a committed baseline and fail on regression.

Both files hold either a JSON object with a "score" key or a bare number.
Exit code 0 means the gate passes, 1 means regression, 2 means bad input.
"""

import argparse
import json
import os
import sys


def read_score(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read().strip()
    except OSError as e:
        sys.stderr.write(f"eval-gate: cannot read {path}: {e}\n")
        sys.exit(2)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        sys.stderr.write(f"eval-gate: {path} is not valid JSON\n")
        sys.exit(2)
    if isinstance(data, dict):
        if "score" not in data:
            sys.stderr.write(f"eval-gate: {path} has no 'score' key\n")
            sys.exit(2)
        data = data["score"]
    try:
        return float(data)
    except (TypeError, ValueError):
        sys.stderr.write(f"eval-gate: score in {path} is not a number\n")
        sys.exit(2)


def summary(lines):
    """Print to the log, and to the job summary when running in Actions."""
    text = "\n".join(lines)
    print(text)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(text + "\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--score-file", required=True)
    p.add_argument("--baseline-file", required=True)
    p.add_argument("--max-regression", type=float, default=0.02)
    p.add_argument("--higher-is-better", default="true")
    args = p.parse_args()

    higher_is_better = args.higher_is_better.strip().lower() != "false"
    score = read_score(args.score_file)

    if not os.path.exists(args.baseline_file):
        summary([
            "## Eval gate: no baseline yet",
            "",
            f"Score: **{score}**. No baseline at `{args.baseline_file}`, "
            "so the gate passes this once.",
            "",
            f"Commit the baseline to arm the gate, for example: "
            f'`echo \'{{"score": {score}}}\' > {args.baseline_file}`',
        ])
        return

    baseline = read_score(args.baseline_file)
    regression = (baseline - score) if higher_is_better else (score - baseline)
    passed = regression <= args.max_regression

    direction = "higher is better" if higher_is_better else "lower is better"
    lines = [
        "## Eval gate: " + ("pass" if passed else "FAIL"),
        "",
        f"- Baseline: {baseline} ({direction})",
        f"- This run: {score}",
        f"- Regression: {max(regression, 0.0):.6g} "
        f"(allowed: {args.max_regression})",
    ]
    if not passed:
        lines += [
            "",
            "The score regressed past the allowed threshold. Either fix the "
            "regression, or update the baseline in this PR if the change in "
            "behavior is intended, so reviewers see it.",
        ]
    summary(lines)
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
