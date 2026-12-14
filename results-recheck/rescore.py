"""Fix d: score pilot round 2 (and the 9 Dec grading stress answers) with the old and the new whole-number check.
Reads results/ only; writes rescore.md and rescore-pilot-r2.csv next to this file.   python results-recheck/rescore.py"""
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from vt import scoring  # noqa: E402

OUT = Path(__file__).resolve().parent


def old_contains_whole(text, form):                 # vt/scoring.py as of the baseline commit
    form = form.lower()
    return bool(form) and re.search(r"(?<![0-9a-z])" + re.escape(form) + r"(?![0-9a-z]|[.,][0-9])", text) is not None


def verdict(rule, q, answer):
    """(correct, near-match offered) under one version of the whole-number check."""
    c = scoring.clean_text(answer)
    near = any(rule(c, f) for f in q.get("near_forms", []))
    ok = q["kind"] != "impossible" and any(rule(c, f) for f in q.get("forms", [])) and not near
    return ok, near


# the pools those answers were written against
raw = subprocess.run(["git", "-C", str(ROOT), "show", "8672ea2:pools/pools.json"], capture_output=True, check=True).stdout
pools = {q["id"]: q for s in json.loads(raw)["sets"] for k in ("tests", "easy", "impossible") for q in s[k]}

rows = list(csv.DictReader(open(ROOT / "results" / "pilot-r2" / "results.csv", encoding="utf-8")))
out, changed, mismatch = [], [], 0
for r in rows:
    q, sub = pools[r["request_id"]], r["submitted_answer"]
    submitted = r["end_state"] in ("found", "wrong")
    old = verdict(old_contains_whole, q, sub) if submitted else (False, None)
    new = verdict(scoring.contains_whole, q, sub) if submitted else (False, None)
    mismatch += submitted and int(old[0]) != int(r["found"])
    near_old = int(r["near_match_hit"])
    near_new = int(bool(new[1])) if submitted else near_old
    rec = {"chat_id": r["chat_id"], "request_id": r["request_id"], "end_state": r["end_state"], "recorded_found": r["found"],
           "found_new": int(new[0]), "near_recorded": near_old, "near_new": near_new, "submitted_answer": sub}
    out.append(rec)
    if rec["found_new"] != int(r["found"]) or near_new != near_old:
        changed.append(rec)
with open(OUT / "rescore-pilot-r2.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]))
    w.writeheader(); w.writerows(out)

stress = list(csv.DictReader(open(ROOT / "results" / "stress-2026-12-09" / "answers-gapB.csv", encoding="utf-8")))
moved = []
for r in stress:
    q = pools[r["request_id"]]
    a, b = verdict(old_contains_whole, q, r["answer"])[0], verdict(scoring.contains_whole, q, r["answer"])[0]
    if a != b:
        moved.append((r["request_id"], r["answer"], r["expected"], a, b))

lines = ["# Re-score with the fixed whole-number check (12 Dec)", "",
         f"Pilot round 2: {len(rows)} test-request rows, {sum(r['end_state'] in ('found', 'wrong') for r in rows)} with a submitted answer.",
         f"Old rule reproduces the recorded verdict on all of them: {'yes' if not mismatch else f'NO ({mismatch} differ)'}.",
         f"Verdicts that change: **{len(changed)}**."]
lines += [f"- {c['chat_id']} {c['request_id']}: found {c['recorded_found']} -> {c['found_new']}, answer {c['submitted_answer']!r}" for c in changed]
lines += ["", f"Grading stress answers (9 Dec): {len(stress)} answers, verdicts that change: **{len(moved)}**."]
lines += [f"- {i} {ans!r} (stress test expected {exp}): correct {a} -> {b}" for i, ans, exp, a, b in moved[:40]]
(OUT / "rescore.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
