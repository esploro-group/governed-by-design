"""Make the synthetic holdouts for the GOV-4 worked check (standard library only).

Scores follow a binormal model: the log-odds of positives are shifted by MU
from those of negatives, which gives a population ROC AUC of about 0.78.
Rows have no real customers behind them.
"""
import csv
import math
import random
import sys

MU = 1.10           # shift of positive log-odds; population AUC = Phi(MU / sqrt(2)) ~ 0.78
INTERCEPT = -3.2    # base log-odds, about a 4% default rate


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))


def make_run(rng, run, first_week, weeks, rows_per_week, bad_rate):
    rows = []
    for w in range(weeks):
        period = f"2025-W{first_week + w:02d}" if run == "A" else f"2026-W{first_week + w:02d}"
        for _ in range(rows_per_week):
            label = 1 if rng.random() < bad_rate else 0
            z = rng.gauss(MU if label else 0.0, 1.0)
            rows.append((run, period, label, round(sigmoid(INTERCEPT + z), 6)))
    return rows


def main(out_path, seed_a, seed_b):
    rows = make_run(random.Random(seed_a), "A", 27, 26, 220, 0.04)
    rows += make_run(random.Random(seed_b), "B", 2, 12, 120, 0.04)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["run", "period", "label", "score"])
        w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
