#!/usr/bin/env python3
"""Section 5.4, "fail again": he labelled every item of one kind (sample.py --all), and his labels are used.

    python judge/owner_labels.py <his folder> <judge labels.csv> <new labels.csv>

The new file is the judge's labels with his in place for every item he labelled (by = owner). Give it to analysis.R --labels.
Refuses unless every item of that kind is covered and filled in.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import judge  # noqa: E402
import sample  # noqa: E402


def read(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def merge(hand: Path, judged: Path, out: Path) -> int:
    hand, out = Path(hand), Path(out)
    if out.exists():
        raise SystemExit(f"REFUSED: {out} exists. Nothing is overwritten.")
    key = {r["hid"]: r for r in read(sample.key_path(hand))}
    mine = {r["hid"]: r["label"].strip() for name in ("reasons", "ends") for r in read(hand / f"hand-{name}.csv")}
    if set(mine) != set(key) or any(r["pool"] != "all" for r in key.values()):
        raise SystemExit("REFUSED: this is not a complete 'every item' folder (sample.py --all).")
    tasks = {r["task"] for r in key.values()}
    if any(mine[h] not in judge.LABELS[r["task"]] for h, r in key.items()):
        raise SystemExit("REFUSED: some labels are empty or not one of the instruction's labels.")
    theirs = {r["item_id"]: mine[h] for h, r in key.items()}
    rows = judge.read_labels(judged)
    left = [r["item_id"] for r in rows if r["task"] in tasks and r["by"] == "judge" and r["item_id"] not in theirs
            and not r["item_id"].startswith("t:")]          # exploratory side-check texts keep the judge's label
    if left:
        raise SystemExit(f"REFUSED: {len(left)} items of that kind have no label of his.")
    for r in rows:
        if r["item_id"] in theirs:
            r.update(label=theirs[r["item_id"]], by="owner", model="")
    have = {r["item_id"] for r in rows}                  # an item the judge never labelled still gets his label
    rows += [{"item_id": r["item_id"], "task": r["task"], "label": mine[h], "by": "owner", "model": "", "utc": "",
              "instruction_sha256": rows[0]["instruction_sha256"] if rows else "owner"} for h, r in key.items() if r["item_id"] not in have]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=judge.COLS)
        w.writeheader()
        w.writerows(rows)
    return len(theirs)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    print(merge(*map(Path, sys.argv[1:4])), "labels of his written")
