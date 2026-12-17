"""Reproduce the holdout ROC AUC and its 90% interval for each run (standard library only).

Usage: python3 reproduce.py holdouts.csv [n_resamples] [seed]

Method: percentile bootstrap over whole periods (period-block). Each resample
draws as many periods as the holdout has, with replacement, keeps every row of
a drawn period, and recomputes ROC AUC from the stored labels and scores.
The model is not refit. Resamples with only one class are skipped.
"""
import csv
import random
import sys
from collections import defaultdict


def roc_auc(labels, scores):
    # Mann-Whitney U with average ranks for ties.
    order = sorted(range(len(scores)), key=scores.__getitem__)
    ranks = [0.0] * len(scores)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and scores[order[j + 1]] == scores[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    n_pos = sum(labels)
    n_neg = len(labels) - n_pos
    rank_sum = sum(r for r, y in zip(ranks, labels) if y == 1)
    return (rank_sum - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def percentile(sorted_values, q):
    # Linear interpolation between closest ranks (the common default).
    pos = (len(sorted_values) - 1) * q / 100.0
    lo = int(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def main(path, n_resamples=499, seed=42):
    runs = defaultdict(lambda: defaultdict(list))
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            runs[row["run"]][row["period"]].append((int(row["label"]), float(row["score"])))
    for run in sorted(runs):
        periods = [runs[run][p] for p in sorted(runs[run])]
        rows = [r for p in periods for r in p]
        labels = [y for y, _ in rows]
        point = roc_auc(labels, [s for _, s in rows])
        rng = random.Random(seed)
        values = []
        for _ in range(n_resamples):
            sample = [r for _ in periods for r in periods[rng.randrange(len(periods))]]
            ys = [y for y, _ in sample]
            if 0 < sum(ys) < len(ys):
                values.append(roc_auc(ys, [s for _, s in sample]))
        values.sort()
        lo, hi = percentile(values, 5), percentile(values, 95)
        print(
            f"Run {run}: {len(periods)} periods, {len(rows)} rows, {sum(labels)} positives; "
            f"ROC AUC {point:.3f} (90% interval {lo:.3f} to {hi:.3f}); "
            f"{len(values)}/{n_resamples} valid resamples, seed {seed}"
        )


if __name__ == "__main__":
    args = sys.argv[1:]
    main(args[0], *(int(a) for a in args[1:3]))
