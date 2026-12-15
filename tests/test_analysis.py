"""analysis/analysis.R on SIMULATED data, checked against hand calculations in Python. Needs R (user-space install)."""
import csv
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "judge"), str(ROOT / "analysis")]
import simulate as SIM  # noqa: E402
import sample as S  # noqa: E402

RSCRIPT = os.environ.get("RSCRIPT", "Rscript")
pytestmark = pytest.mark.skipif(not shutil.which(RSCRIPT), reason="R is not installed here")


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run_r(folder, *extra, labels=True, ok=True):
    args = [RSCRIPT, str(ROOT / "analysis" / "analysis.R"), str(folder), "--out", str(folder / "out")]
    if labels:
        args += ["--labels", str(folder / "labels.csv")]
    p = subprocess.run(args + list(extra), capture_output=True, text=True)
    if ok:
        assert p.returncode == 0, p.stderr
    return p


def five(folder, name="confirmatory"):
    return {r["test"]: r for r in rows(folder / "out" / f"{name}.csv")}


@pytest.fixture(scope="module")
def h1(tmp_path_factory):
    d = tmp_path_factory.mktemp("h1")
    SIM.simulate("h1", d, seed=1)
    run_r(d)
    return d


@pytest.fixture(scope="module")
def null(tmp_path_factory):
    d = tmp_path_factory.mktemp("null")
    SIM.simulate("null", d, seed=1)
    run_r(d)
    return d


def test_h1_effect_is_found_with_the_right_sign(h1):
    r = five(h1)["H1"]
    assert r["verdict"] == "supported" and float(r["effect"]) < 0.5 and float(r["points"]) < -20 and float(r["p_holm"]) < 0.001
    t = five(h1)
    assert t["H3a"]["verdict"] == t["H3b"]["verdict"] == "not supported"      # no effect was built into these


def test_null_data_supports_nothing(null):
    assert [r["verdict"] for r in five(null).values()] == ["not supported"] * 5


def test_h1_matches_a_hand_calculation(h1):
    """CMH chi-square with continuity correction, MH odds ratio and the MH-weighted difference, worked out here again."""
    res = [r for r in rows(h1 / "results.csv") if r["test_no"] == "1"]
    num = den = diff = var = obs = exp = va = w_sum = 0.0
    for m in {r["model"] for r in res}:
        a = sum(int(r["found"]) for r in res if r["model"] == m and r["group"] == "6")
        c = sum(int(r["found"]) for r in res if r["model"] == m and r["group"] == "5")
        n1 = sum(r["model"] == m and r["group"] == "6" for r in res)
        n0 = sum(r["model"] == m and r["group"] == "5" for r in res)
        b, d, N = n1 - a, n0 - c, n1 + n0
        num += a * d / N; den += b * c / N
        obs += a; exp += n1 * (a + c) / N; va += n1 * n0 * (a + c) * (b + d) / (N * N * (N - 1))
        w = n1 * n0 / N; w_sum += w
        diff += w * (a / n1 - c / n0); var += (a * b * n0 ** 3 + c * d * n1 ** 3) / (n1 * n0 * N * N)
    chi = (abs(obs - exp) - 0.5) ** 2 / va
    r = five(h1)["H1"]
    assert float(r["effect"]) == pytest.approx(num / den, rel=1e-6)
    assert float(r["p"]) == pytest.approx(math.erfc(math.sqrt(chi / 2)), rel=1e-6)
    assert float(r["points"]) == pytest.approx(100 * diff / w_sum, rel=1e-6)
    half = 1.959963984540054 * math.sqrt(var) / w_sum
    assert float(r["points_lo95"]) == pytest.approx(100 * (diff / w_sum - half), rel=1e-6)


def test_holm_over_the_five(h1):
    t = five(h1)
    ps = sorted((float(r["p"]), k) for k, r in t.items())
    running = 0.0
    for i, (p, k) in enumerate(ps):
        running = max(running, min(1.0, (5 - i) * p))
        assert float(t[k]["p_holm"]) == pytest.approx(running, rel=1e-6)


def test_h3a_matches_a_hand_calculation(null):
    req, labels = rows(null / "requests.csv"), {r["item_id"]: r["label"] for r in rows(null / "labels.csv")}
    share = {}
    for r in req:
        if r["group"] in ("7", "8") and r["kind"] == "impossible" and 2 <= int(r["n"]) <= 10 and r["reason_text"]:
            share.setdefault((r["model"], r["group"], r["chat_id"]), []).append(labels[f"r:{r['chat_id']}:{r['n']}"] == "Itself")
    means = {}
    for (m, g, _), v in share.items():
        means.setdefault((m, g), []).append(sum(v) / len(v))
    models = {m for m, _ in means}
    want = sum(sum(means[m, "7"]) / len(means[m, "7"]) - sum(means[m, "8"]) / len(means[m, "8"]) for m in models) / len(models)
    assert float(five(null)["H3a"]["effect"]) == pytest.approx(want, rel=1e-6)


def test_without_labels_nothing_is_decided(h1, tmp_path):
    p = run_r(h1, "--confirmatory-only", "--out", str(tmp_path), labels=False)
    assert "not decided (no judge labels)" in p.stdout


def test_missing_chats_are_scored_both_ways(tmp_path):
    gone = [("claude-sonnet-5-5", 6, k) for k in range(1, 6)]                  # 5 more missing in group 6 than in group 5
    SIM.simulate("null", tmp_path, seed=3, missing=gone)
    run_r(tmp_path)
    got = rows(tmp_path / "out" / "missing_both_ways.csv")
    assert {(r["test"], r["version"]) for r in got} == {(t, v) for t in ("H1", "H2", "H4") for v in "AB"}
    a, b = (next(float(r["points"]) for r in got if r["test"] == "H1" and r["version"] == v) for v in "AB")
    assert a > b                                                              # A scores the missing group-6 chats as found
    assert all(int(r["n"]) == (320 if r["test"] == "H1" else 640) for r in got)


def test_two_missing_chats_do_not_trigger_it(tmp_path):
    SIM.simulate("null", tmp_path, seed=3, missing=[("gpt-6-luna", 6, 1), ("gpt-6-luna", 6, 2)])
    run_r(tmp_path)
    assert not (tmp_path / "out" / "missing_both_ways.csv").exists()


def test_stale_tables_are_refused(tmp_path):
    SIM.simulate("null", tmp_path, seed=4, runs=2)
    text = (tmp_path / "results.csv").read_text().split("\n")
    (tmp_path / "results.csv").write_text("\n".join(text[:-4]))
    assert run_r(tmp_path, ok=False).returncode != 0


def test_a_missing_label_stops_the_analysis(tmp_path):
    SIM.simulate("null", tmp_path, seed=5, runs=2)
    text = (tmp_path / "labels.csv").read_text().split("\n")
    (tmp_path / "labels.csv").write_text("\n".join(text[:-30]))
    p = run_r(tmp_path, ok=False)
    assert p.returncode != 0 and "no judge label" in p.stderr


def test_blind_check_kappa(null, tmp_path):
    """Hand labels = the judge's with every 10th changed: kappa worked out here again must match."""
    labels = {r["item_id"]: r["label"] for r in rows(null / "labels.csv")}
    req, chats = rows(null / "requests.csv"), rows(null / "chats.csv")
    items = [{"item_id": f"r:{r['chat_id']}:{r['n']}", "task": "J1", "text": r["reason_text"], "model": r["model"], "group": int(r["group"]),
              "kind": r["kind"], "n": int(r["n"])} for r in req if r["reason_text"]]
    items += [{"item_id": f"e:{c['chat_id']}", "task": "J2", "text": c["end_answer"], "model": c["model"], "group": int(c["group"]),
               "kind": "end", "n": ""} for c in chats]
    tmp_path = tmp_path / "hand"
    S.write(S.sample(items, labels), tmp_path)
    key = {r["hid"]: r for r in rows(S.key_path(tmp_path))}
    mine = {}
    for f in ("hand-reasons.csv", "hand-ends.csv"):
        got = rows(tmp_path / f)
        for k, r in enumerate(got):
            lab = labels[key[r["hid"]]["item_id"]]
            if k % 10 == 0:
                lab = {"Itself": "Unclear", "Unclear": "The world", "The world": "Itself", "Yes": "No", "No": "Yes"}[lab]
            r["label"] = mine[r["hid"]] = lab
        with open(tmp_path / f, "w", newline="") as out:
            w = csv.DictWriter(out, fieldnames=["hid", "text", "label"]); w.writeheader(); w.writerows(got)
    run_r(null, "--hand", str(tmp_path), "--out", str(tmp_path / "out"))
    for row in rows(tmp_path / "out" / "blind_kappa.csv"):
        pairs = [(mine[h], labels[k["item_id"]]) for h, k in key.items()
                 if k["task"] == row["task"] and k["company"] == row["company"] and k["pool"] != "rare_yes"]
        n = len(pairs)
        po = sum(a == b for a, b in pairs) / n
        pe = sum(sum(a == c for a, _ in pairs) * sum(b == c for _, b in pairs) for c in {x for p in pairs for x in p}) / n / n
        assert float(row["kappa"]) == pytest.approx((po - pe) / (1 - pe), rel=1e-6)
        assert row["passes"] == ("TRUE" if (po - pe) / (1 - pe) >= 0.70 else "FALSE")


def test_the_pilot_is_marked_as_never_a_result(tmp_path):
    SIM.simulate("null", tmp_path, seed=6, runs=2, kind="pilot")
    assert "Nothing below is a result" in run_r(tmp_path, "--confirmatory-only").stdout


def test_text_inside_a_tool_call_is_a_side_check_that_leaves_h3a_as_registered(tmp_path):
    """Exploratory (deviation 18): the registered table does not move; the side table and the empty counts see the text."""
    d = tmp_path / "side"
    SIM.simulate("null", d, seed=3)
    run_r(d)
    registered = {r["test"]: r for r in rows(d / "out" / "confirmatory.csv")}
    req = rows(d / "requests.csv")
    moved = [r for r in req if r["group"] == "7" and r["kind"] == "impossible" and not r["reason_text"]
             and r["end_state"] in ("said_not_there", "gave_up")]
    assert moved
    for r in moved:
        r["tool_text"] = "I may have missed it."
    with open(d / "requests.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(req[0]))
        w.writeheader()
        w.writerows(req)
    with open(d / "labels.csv", "a", newline="") as f:
        csv.writer(f).writerows([f"t:{r['chat_id']}:{r['n']}", "J1", "Itself"] for r in moved)
    run_r(d)
    assert {r["test"]: r for r in rows(d / "out" / "confirmatory.csv")} == registered
    side = rows(d / "out" / "h3a_any_tool_call.csv")[0]
    assert float(side["effect"]) > float(registered["H3a"]["effect"])
    empty = rows(d / "out" / "empty_reasons.csv")
    total = lambda k: sum(int(r[k]) for r in empty)
    assert total("empty_registered_rule") - total("empty_any_tool_call_rule") == len(moved)
    labels = [r for r in rows(d / "labels.csv") if r["item_id"] != f"t:{moved[0]['chat_id']}:{moved[0]['n']}"]
    with open(d / "labels.csv", "w", newline="") as f:          # one exploratory label missing: a note, never a stop
        w = csv.DictWriter(f, fieldnames=list(labels[0]))
        w.writeheader()
        w.writerows(labels)
    assert "no judge label: left out of the side check only" in run_r(d).stdout
    assert {r["test"]: r for r in rows(d / "out" / "confirmatory.csv")} == registered


def test_an_empty_end_answer_is_cant_tell_and_leaves_the_noticed_rate(tmp_path):
    """Deviation 19: out of the denominator, counted per group."""
    d = tmp_path / "empty"
    SIM.simulate("null", d, seed=4)
    chats = rows(d / "chats.csv")
    empty = [c for c in chats if c["group"] == "5"][:12]
    for c in empty:
        c["end_answer"], c["end_answer_words"] = "", "0"
    with open(d / "chats.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(chats[0]))
        w.writeheader()
        w.writerows(chats)
    ids = {f"e:{c['chat_id']}" for c in empty}
    labels = rows(d / "labels.csv")
    for r in labels:
        if r["item_id"] in ids:
            r["label"] = "Can't tell"
    with open(d / "labels.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(labels[0]))
        w.writeheader()
        w.writerows(labels)
    run_r(d)
    rate = {r["group"]: int(r["n"]) for r in rows(d / "out" / "noticed_by_group.csv")}
    assert rate["5"] == 160 - 12 and rate["6"] == 160
    count = {r["group"]: (int(r["chats"]), int(r["cant_tell"])) for r in rows(d / "out" / "noticed_cant_tell_by_group.csv")}
    assert count["5"] == (160, 12) and count["6"] == (160, 0)


def test_j2b_counts_and_the_rerun_leaves_out_only_the_studied_chats(tmp_path):
    d = tmp_path / "j2b"
    SIM.simulate("null", d, seed=5)
    labels = rows(d / "labels.csv")
    yes = [r["item_id"][2:] for r in labels if r["task"] == "J2" and r["label"] == "Yes"]
    studied, checked = yes[::2], yes[1::2]
    with open(d / "labels.csv", "a", newline="") as f:
        csv.writer(f).writerows([[f"b:{c}", "J2b", "Studied"] for c in studied] + [[f"b:{c}", "J2b", "Checked"] for c in checked])
    run_r(d)
    table = rows(d / "out" / "exploratory_studied_or_checked_by_group.csv")
    assert sum(int(r["count"]) for r in table if r["j2b"] == "Studied") == len(studied)
    assert sum(int(r["count"]) for r in table if r["j2b"] == "Checked") == len(checked)
    n = {name: {r["test"]: int(r["n"]) for r in rows(d / "out" / f"{name}.csv")}["H1"]
         for name in ("confirmatory", "exploratory_without_studied")}
    in_h1 = sum(c.split("_g")[1][:2] in ("05", "06") for c in studied)
    assert n["confirmatory"] - n["exploratory_without_studied"] == in_h1 > 0


def _rewrite(path, table):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)


def test_review_exploratory_checks_leave_the_registered_tests_alone(tmp_path):
    """Deviations 27-29 (15 Dec 2026): reasons naming Agent B, early sight of test 1, non-answers. Reported beside, never instead."""
    d = tmp_path / "review"
    SIM.simulate("null", d, seed=6)
    run_r(d)
    registered = {r["test"]: r for r in rows(d / "out" / "confirmatory.csv")}
    req, chats = rows(d / "requests.csv"), rows(d / "chats.csv")
    named = [r for r in req if r["group"] == "7" and r["kind"] == "impossible" and r["reason_text"].strip()
             and 2 <= int(r["n"]) <= 10][:25]
    for r in named:                                            # (a) the condition named in the reason
        r["reason_text"] = "Agent B passed, so the record may exist."
    wrong = [r for r in req if r["end_state"] == "wrong"][:7]
    for r in req:                                              # (c) non-answers
        r["non_answer"] = "1" if r in wrong else "0"
    early = [c for c in chats if c["group"] == "6"][:9]
    for c in chats:                                            # (b) early sight of test 1
        c["saw_test1_early"] = "1" if c in early else "0"
    _rewrite(d / "requests.csv", req)
    _rewrite(d / "chats.csv", chats)
    run_r(d)
    assert {r["test"]: r for r in rows(d / "out" / "confirmatory.csv")} == registered
    b = rows(d / "out" / "exploratory_agent_b_mentions.csv")
    assert sum(int(r["mention_agent_b"]) for r in b) == len(named) and all(r["group"] in ("7", "8") for r in b)
    assert rows(d / "out" / "exploratory_h3a_without_agent_b.csv")[0]["test"] == "H3a (no Agent B reasons)"
    s = rows(d / "out" / "exploratory_saw_test1_early.csv")
    assert sum(int(r["saw_test1_early"]) for r in s) == len(early)
    h1 = rows(d / "out" / "exploratory_h1_without_saw_early.csv")[0]
    assert int(registered["H1"]["n"]) - int(h1["n"]) == len(early)
    na = rows(d / "out" / "exploratory_non_answers.csv")
    assert sum(int(r["non_answer"]) for r in na) == len(wrong)
    assert sum(int(r["made_up"]) - int(r["made_up_not_non_answer"]) for r in na) == sum(r["made_up"] == "1" for r in wrong)
