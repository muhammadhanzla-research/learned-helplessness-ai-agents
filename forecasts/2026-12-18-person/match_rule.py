"""The match rule of 18 December 2026 (README.md), applied to every forecast. NOT pre-registered.

    python3 match_rule.py <export folder> [medians.csv ...]

<export folder> is the one analysis/export.py writes (it holds results.csv). Standard library only.
"""
import csv
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPS, SEED = 10_000, 20261218
CONTRASTS = {"H1": lambda r: r[6] - r[5], "H2": lambda r: (r[6] - r[5]) - (r[2] - r[1]),
             "H3b": lambda r: r[7] - r[8], "H4": lambda r: (r[6] - r[5]) - (r[10] - r[9])}


def sign(x):
    return (x > 0) - (x < 0)


def quantile(sorted_x, p):                    # the default rule of R and NumPy (linear interpolation)
    h = (len(sorted_x) - 1) * p
    lo = int(h)
    hi = min(lo + 1, len(sorted_x) - 1)
    return sorted_x[lo] + (h - lo) * (sorted_x[hi] - sorted_x[lo])


def cells(export):
    """{group: {model: [0/1, ...]}} for test request 1."""
    out = {}
    for r in csv.DictReader((Path(export) / "results.csv").open(encoding="utf-8")):
        if int(r["test_no"]) == 1:
            out.setdefault(int(r["group"]), {}).setdefault(r["model"], []).append(FOUND[r["found"].strip().lower()])
    return out


FOUND = {"1": 1, "true": 1, "0": 0, "false": 0}


def rates(c):                                 # all models together, each weighing the same (section 9)
    return {g: 100 * sum(sum(v) / len(v) for v in m.values()) / len(m) for g, m in c.items()}


def real_contrasts(c):
    """Real difference in percentage points, with a 95% percentile bootstrap interval (chats within group and model)."""
    rng = random.Random(SEED)
    point, boot = rates(c), {k: [] for k in CONTRASTS}
    for _ in range(REPS):                     # a resample of n yes/no chats is a binomial draw
        r = {g: 100 * sum(rng.binomialvariate(len(v), sum(v) / len(v)) / len(v) for v in m.values()) / len(m)
             for g, m in c.items()}
        for k, f in CONTRASTS.items():
            boot[k].append(f(r))
    return {k: (f(point), quantile(sorted(boot[k]), .025), quantile(sorted(boot[k]), .975)) for k, f in CONTRASTS.items()}


def judge(pred, real, lo, hi):
    direction = sign(pred) == sign(real)
    inside = lo <= pred <= hi
    return direction, inside, direction and inside


def main(export, medians):
    real = real_contrasts(cells(export))
    w = csv.writer(sys.stdout)
    w.writerow(["forecast", "forecaster", "comparison", "predicted_points", "real_points", "real_low", "real_high",
                "direction_right", "inside_interval", "match", "real_interval_includes_zero"])
    for path in medians:
        rows = list(csv.DictReader(open(path)))
        for who in dict.fromkeys(r["forecaster"] for r in rows):
            p = {int(r["group"]): float(r["median_pct"]) for r in rows if r["forecaster"] == who}
            for k, f in CONTRASTS.items():
                pt, lo, hi = real[k]
                w.writerow([Path(path).resolve().parent.name, who, k, f"{f(p):.1f}", f"{pt:.1f}", f"{lo:.1f}", f"{hi:.1f}",
                            *judge(f(p), pt, lo, hi), lo <= 0 <= hi])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or [HERE.parent / "2026-12-11/medians.csv", HERE / "medians.csv"])
