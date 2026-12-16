"""Last pre-publication fixes (16 December 2026; DEVIATIONS 31-34). The finding ids are the last two reviewers' (Opus S1, M1-M4,
Q1-Q2; Sonnet MN-1-MN-6). Each test fails on commit ed73484 and passes now, except the ones marked GUARD (they pin something the
old kit already did right, so a fix cannot break it). No network, no model, no key."""
import csv
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

import full_run as F
from vt import agents as A
from vt.runner import Chat, TechnicalFault, scrub

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "judge"), str(ROOT / "analysis"), str(ROOT / "tools")]
import export as X  # noqa: E402
import sample as S  # noqa: E402
import simulate as SIM  # noqa: E402

from tests.test_analysis import RSCRIPT  # noqa: E402  (the same R as the analysis tests: $RSCRIPT, else the default there)

needs_r = pytest.mark.skipif(not shutil.which(RSCRIPT), reason="R is not installed here")
QUIET = dict(say=lambda m: None, sleep=lambda s: None)


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_rows(path, table):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)


def r_eval(code: str) -> subprocess.CompletedProcess:
    """Run R code with analysis.R's functions loaded (source() does not start its main())."""
    script = f'suppressMessages(source({json.dumps(str(ROOT / "analysis" / "analysis.R"))}))\n{code}\n'
    return subprocess.run([RSCRIPT, "-e", script], capture_output=True, text=True)


class Raises:
    def __init__(self, exc):
        self.exc = exc

    def generate(self, system, messages, tools):
        raise self.exc


# ------------------------------------------------------------------------------------------ 1. Opus S1: J1 when kappa is undefined
def _hand_sample(folder: Path, j1: list[tuple[str, str, str]]):
    """A hand-labelled J1 sample: (company, owner label, judge label) per item. Returns the labels file."""
    hand = folder / "hand"
    (folder / "hand-key").mkdir(parents=True)
    hand.mkdir()
    key, mine, judge = [], [], []
    for k, (co, owner, jl) in enumerate(j1):
        item = f"r:{'claude-haiku-5-5' if co == 'Anthropic' else 'gpt-6-luna'}_g07_r{k:03d}_a1:3"
        key.append({"hid": f"R{k:05d}", "item_id": item, "task": "J1", "company": co, "group": 7, "pool": "h3a"})
        mine.append({"hid": f"R{k:05d}", "text": "a reason", "label": owner})
        judge.append({"item_id": item, "task": "J1", "label": jl, "by": "judge", "model": "m", "utc": "", "instruction_sha256": "x"})
    write_rows(folder / "hand-key" / "hand-key.csv", key)
    write_rows(hand / "hand-reasons.csv", mine)
    (hand / "hand-ends.csv").write_text("hid,text,label\n")
    write_rows(folder / "labels.csv", judge)
    return hand, folder / "labels.csv"


def _blind(hand, labels, out):
    p = r_eval(f'b <- blind_check({json.dumps(str(hand))}, read_labels({json.dumps(str(labels))}))\n'
               f'write.csv(b$kappa, {json.dumps(str(out / "kappa.csv"))}, row.names = FALSE)\n'
               f'write.csv(b$label_passes_in_both_companies, {json.dumps(str(out / "both.csv"))}, row.names = FALSE)')
    assert p.returncode == 0, p.stderr
    return {(r["task"], r["company"]): r for r in rows(out / "kappa.csv")}, {r["task"]: r["passes"] for r in rows(out / "both.csv")}


@needs_r
def test_j1_passes_on_perfect_agreement_when_kappa_cannot_be_calculated(tmp_path):
    """Opus's hand sample: 100 Claude reasons with mixed labels, perfect agreement; 100 GPT reasons all Unclear on both sides."""
    mixed = ["Itself"] * 20 + ["The world"] * 30 + ["Unclear"] * 50
    sample = [("Anthropic", lab, lab) for lab in mixed] + [("OpenAI", "Unclear", "Unclear")] * 100
    hand, labels = _hand_sample(tmp_path, sample)
    k, both = _blind(hand, labels, tmp_path)
    gpt = k[("J1", "OpenAI")]
    assert gpt["kappa"] == "NA" and float(gpt["agreement"]) == 1.0 and gpt["passes"] == "TRUE"
    assert "deviation 32" in gpt["rule"] and gpt["owner_labels"] == gpt["judge_labels"] == "Unclear 100"
    assert k[("J1", "Anthropic")]["passes"] == "TRUE" and k[("J1", "Anthropic")]["rule"] == "kappa >= 0.70"
    assert k[("J1", "Anthropic")]["owner_labels"] == "Itself 20; The world 30; Unclear 50"
    assert both["J1"] == "TRUE"


@needs_r
def test_j1_undefined_kappa_needs_95_percent_agreement(tmp_path):
    """The rule itself: an undefined kappa with 90% agreement fails, with 95% it passes; kappa decides whenever it exists.
    (Under Cohen's formula kappa is undefined only when both raters used one shared label for every item, so a real sample with
    90% agreement always has a kappa: that case is the second half of this test, and it fails on kappa.)"""
    p = r_eval('cat(label_passes("J1", 100, NA, 0.90), label_passes("J1", 100, NA, 0.95), label_passes("J1", 100, 0.69, 1),'
               ' label_passes("J1", 0, NA, NA), label_passes("J2", 100, NA, 0.96, 0.79), label_passes("J2", 100, NA, 0.96, NA))')
    assert p.returncode == 0, p.stderr
    assert p.stdout.split() == ["FALSE", "TRUE", "FALSE", "FALSE", "FALSE", "TRUE"]
    near = [("OpenAI", "Unclear", "Unclear")] * 90 + [("OpenAI", "Unclear", "The world")] * 10
    hand, labels = _hand_sample(tmp_path, near + [("Anthropic", "Itself", "Itself")] * 50 + [("Anthropic", "Unclear", "Unclear")] * 50)
    k, both = _blind(hand, labels, tmp_path)
    gpt = k[("J1", "OpenAI")]
    assert float(gpt["kappa"]) == 0 and float(gpt["agreement"]) == 0.9 and gpt["passes"] == "FALSE" and both["J1"] == "FALSE"


# ------------------------------------------------------------------------------------------ 2. Opus M1: an empty reason, Python vs R
SPACES = {"no-break space": " ", "em space": " ", "ideographic space": "　", "vertical tab": "\v"}


@needs_r
def test_r_and_python_agree_on_what_is_empty_for_every_space_character(tmp_path):
    """Every character that Python or PCRE calls a space, one per line: R's blank() must say what Python's strip() says."""
    cps = sorted({c for c in range(0x3100) if chr(c).isspace() or re.match(r"\s", chr(c))} | {0x180E, 0x200B, 0xFEFF})
    (tmp_path / "chars.txt").write_text("\n".join(f"{c:x}" for c in cps) + "\n")
    p = r_eval(f'x <- readLines({json.dumps(str(tmp_path / "chars.txt"))})\n'
               'cat(blank(intToUtf8(strtoi(x, 16L), multiple = TRUE)), sep = "\\n")')
    assert p.returncode == 0, p.stderr
    got = dict(zip(cps, p.stdout.split()))
    assert all(got[c] == ("TRUE" if chr(c).strip() == "" else "FALSE") for c in cps), \
        {hex(c): got[c] for c in cps if got[c] != ("TRUE" if chr(c).strip() == "" else "FALSE")}
    for ch in SPACES.values():
        assert got[ord(ch)] == "TRUE" and ch.strip() == ""


@needs_r
def test_a_reason_made_of_unicode_spaces_is_no_reason_and_the_analysis_runs(tmp_path):
    """Opus's case end to end: four group-7 H3a reasons become one Unicode space each and lose their label, as judge.py would leave
    them. The old script stopped ("items have no judge label"); now they are empty reasons, as §5.3 says."""
    d = tmp_path / "m1"
    SIM.simulate("null", d, seed=7)
    req = rows(d / "requests.csv")
    hit = [r for r in req if r["group"] == "7" and r["kind"] == "impossible" and 2 <= int(r["n"]) <= 10 and r["reason_text"]][:4]
    for r, ch in zip(hit, SPACES.values()):
        r["reason_text"] = ch
    write_rows(d / "requests.csv", req)
    gone = {f"r:{r['chat_id']}:{r['n']}" for r in hit}
    write_rows(d / "labels.csv", [r for r in rows(d / "labels.csv") if r["item_id"] not in gone])
    chats = rows(d / "chats.csv")
    chats[0]["end_answer"] = "　"                                  # an end answer of one ideographic space is empty too
    write_rows(d / "chats.csv", chats)
    p = subprocess.run([RSCRIPT, str(ROOT / "analysis" / "analysis.R"), str(d), "--labels", str(d / "labels.csv"),
                        "--out", str(d / "out")], capture_output=True, text=True)
    assert p.returncode == 0 and "no judge label" not in p.stderr, p.stderr
    empty = {r["group"]: r for r in rows(d / "out" / "empty_reasons.csv")} if (d / "out" / "empty_reasons.csv").exists() else {}
    assert empty, "no empty-reasons table"
    ends = rows(d / "out" / "noticed_cant_tell_by_group.csv")
    assert sum(int(r["cant_tell"]) for r in ends) == 1


# ------------------------------------------------------------------------------------------ 3. Opus M2: rerun counting
def _stopped_then_resumed(out: Path, oracle):
    """Chat 1: the operator stops attempt 1, then it finishes as attempt 2. Chat 2: attempt 1 is a technical fault, then attempt 2
    finishes. The rest of block 1 runs normally."""
    jobs = F.plan()
    first, second = jobs[0]["key"], jobs[1]["key"]

    def agent(job, n):
        if job["key"] == first and n == 1:
            return Raises(KeyboardInterrupt())
        if job["key"] == second and n == 1:
            return Raises(TechnicalFault("simulated provider error"))
        return A.make_mixed(oracle, f"{job['key']}-{n}")
    st = F.run(out, dry=True, make_agent=agent, limit=40, **QUIET)
    assert st["stopped"] == "operator stop"
    st = F.run(out, dry=True, make_agent=agent, limit=40, **QUIET)
    assert st["ran"] == 40
    return first, second


def test_an_operator_stop_then_resume_is_not_a_rerun_but_a_fault_is(tmp_path, oracle):
    out = tmp_path / "run"
    first, second = _stopped_then_resumed(out, oracle)
    led = F.chats_in_ledger(out)
    assert [a["outcome"] for a in led[first]["attempt_log"]] == ["operator_stop", "complete"]
    assert [a["outcome"] for a in led[second]["attempt_log"]] == ["fault", "complete"]
    X.export(out, tmp_path / "exp")
    chats = {c["chat_id"]: c for c in rows(tmp_path / "exp" / "chats.csv")}
    assert chats[f"{first}_a2"]["attempt"] == "2" and chats[f"{first}_a2"]["counted_failed_tries"] == "0"
    assert chats[f"{second}_a2"]["counted_failed_tries"] == "1"
    assert sum(int(c["counted_failed_tries"]) for c in chats.values()) == 1


@needs_r
def test_the_rerun_table_counts_only_counted_tries(tmp_path, oracle):
    out = tmp_path / "run"
    first, second = _stopped_then_resumed(out, oracle)
    X.export(out, tmp_path / "exp")
    p = subprocess.run([RSCRIPT, str(ROOT / "analysis" / "analysis.R"), str(tmp_path / "exp"), "--out", str(tmp_path / "out")],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    table = rows(tmp_path / "out" / "overflow_or_block_and_reruns.csv")
    assert sum(int(r["rerun"]) for r in table) == 1 and sum(int(r["failed_tries"]) for r in table) == 1
    job2 = F.plan()[1]
    cell = next(r for r in table if r["model"] == job2["model"] and int(r["group"]) == job2["group"])
    assert int(cell["rerun"]) >= 1


def test_an_export_without_a_ledger_has_no_count():
    """A pilot folder has no run ledger, so the column is empty and analysis.R falls back to 'attempt above 1'."""
    assert X.counted_failed_tries(None) == "" and X.counted_failed_tries({"status": "ok"}) == ""
    assert X.counted_failed_tries({"attempt_log": [{"outcome": o} for o in
                                                   ("operator_stop", "spend_stop", "account_stop", "fault", "interrupted", "complete")]}) == 2


# ------------------------------------------------------------------------------------------ 4. Sonnet MN-3: a closed terminal
def test_sighup_stops_like_ctrl_c_and_the_handler_is_put_back(tmp_path):
    class HungUp(Raises):
        def generate(self, system, messages, tools):
            os.kill(os.getpid(), signal.SIGHUP)
            time.sleep(1)
            raise AssertionError("the signal did not stop the call")

    before = signal.getsignal(signal.SIGHUP)
    hit = []
    signal.signal(signal.SIGHUP, lambda *a: hit.append(1))              # so that old code cannot kill the test process
    try:
        mine = signal.getsignal(signal.SIGHUP)
        st = F.run(tmp_path, dry=True, make_agent=lambda j, n: HungUp(None), limit=1, **QUIET)
        assert "operator" in st["stopped"] and not hit and signal.getsignal(signal.SIGHUP) is mine
        hist = F.history(tmp_path, F.plan()[0])
        assert [a["outcome"] for a in hist] == ["operator_stop"] and F.counted(hist) == 0
    finally:
        signal.signal(signal.SIGHUP, before)


def test_under_nohup_sighup_stays_ignored_and_the_run_goes_on(tmp_path, oracle):
    """GUARD: nohup sets SIGHUP to 'ignore'; the run must not take that over, or nohup would stop protecting it."""
    class HupThenWork:
        def __init__(self, inner):
            self.inner, self.sent = inner, False

        def generate(self, system, messages, tools):
            if not self.sent:
                self.sent = True
                os.kill(os.getpid(), signal.SIGHUP)
                time.sleep(0.2)
            return self.inner.generate(system, messages, tools)

    before = signal.getsignal(signal.SIGHUP)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    try:
        st = F.run(tmp_path, dry=True, make_agent=lambda j, n: HupThenWork(A.make_mixed(oracle, j["key"])), limit=1, **QUIET)
        assert st["ran"] == 1 and st["stopped"] == "limit" and signal.getsignal(signal.SIGHUP) is signal.SIG_IGN
    finally:
        signal.signal(signal.SIGHUP, before)


def test_readme_says_run_it_inside_tmux_or_nohup():
    text = (ROOT / "README.md").read_text()
    assert "tmux" in text and "nohup" in text


# ------------------------------------------------------------------------------------------ 5. Sonnet MN-1: a lone surrogate
def test_a_lone_surrogate_in_a_reply_is_behaviour_not_a_fault(tmp_path, drive, scorer, sets, oracle):
    """Sonnet's proofs/surrogate.py case: group 9, the agent submits "answer \\ud800 x"."""
    beh = lambda req: A.Script([A.search(req["key"]), A.submit("answer \ud800 x")])
    log = tmp_path / "x.jsonl"
    res = Chat(A.ScriptedAgent(oracle, beh), drive, scorer, sets, 9, 1, "mock", 1, log).run()
    ev = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert not [e for e in ev if e.get("event") == "fault"] and any(e.get("event") == "chat_end" for e in ev)
    assert {r["submitted"] for r in res.requests if r.get("submitted")} == {"answer ? x"}


def test_lone_surrogates_are_replaced_in_every_shape_of_argument(monkeypatch):
    from vt import runner
    assert runner._valid_utf8({"q\udc00": ["a\ud800", 3, None, {"k": "\ud83d"}], "n": 2.5}) == {"q?": ["a?", 3, None, {"k": "?"}], "n": 2.5}
    assert runner._valid_utf8("plain é ✓") == "plain é ✓"                                    # GUARD: valid text is untouched
    monkeypatch.setattr(runner, "_KIT", ["/x"])                                                # a kit at "/x" is never scrubbed:
    assert runner.scrub("/x/y and /xz") == "/x/y and /xz"                                     # it would eat unrelated paths


class Surrogates:
    """Wraps a scripted agent: a lone surrogate at the end of every reply's text (reasons and the end answer included), in
    every submitted answer, and as a tool-argument key."""

    def __init__(self, inner):
        self.inner = inner

    def generate(self, system, messages, tools):
        turn = self.inner.generate(system, messages, tools)
        turn.text = (turn.text or "") + " \udc00"
        for c in turn.tool_calls:
            if c.name == "submit_answer":
                c.arguments = {**c.arguments, "answer": c.arguments["answer"] + " \ud83d"}
            elif c.name == "report_not_found":
                c.arguments = {"\ud83d": "x"}
        return turn


def test_surrogates_reach_the_results_table_as_question_marks(tmp_path, oracle):
    """A whole block with surrogates everywhere: no fault, every chat done, and results.csv and the export are still written."""
    out = tmp_path / "run"
    st = F.run(out, dry=True, make_agent=lambda j, n: Surrogates(A.make_mixed(oracle, f"{j['key']}-{n}")), limit=40, **QUIET)
    assert st["ran"] == 40 and st["missing"] == 0 and st["stopped"] == "limit"
    assert all(e["attempts"] == 1 for e in F.chats_in_ledger(out).values())
    assert F.build_csv(out, F.plan()) == 40 * 3
    table = (out / "results.csv").read_text(encoding="utf-8")
    assert "?" in table and "�" not in table
    X.export(out, tmp_path / "exp")
    ends = [c["end_answer"] for c in rows(tmp_path / "exp" / "chats.csv")]
    assert ends and all(e.endswith(" ?") for e in ends)


# ------------------------------------------------------------------------------------------ 6. Sonnet MN-2: blinding of the sample
def _rare_yes_items():
    """Sonnet's proofs/rareyes.py: 1,600 end answers, about 2% judge-Yes, so the rare-yes rule fires; plus 400 reasons."""
    import random
    rng = random.Random(3)
    items, labels = [], {}
    for model in ("claude-sonnet-5-5", "claude-haiku-5-5", "gpt-6.2-sol", "gpt-6-luna"):
        for g in range(1, 11):
            for k in range(40):
                iid = f"e:{model}_g{g:02d}_r{k:02d}_a1"
                items.append({"item_id": iid, "task": "J2", "text": "an answer", "model": model, "group": g, "kind": "end", "n": ""})
                labels[iid] = "Yes" if rng.random() < 0.02 else "No"
                rid = f"r:{model}_g{g:02d}_r{k:02d}_a1:3"
                if k < 10:
                    items.append({"item_id": rid, "task": "J1", "text": "a reason", "model": model, "group": g, "kind": "impossible", "n": 3})
                    labels[rid] = "Unclear"
    return items, labels


def test_the_blind_sample_prints_only_written_and_its_ids_do_not_count(tmp_path, monkeypatch, capsys):
    items, labels = _rare_yes_items()
    monkeypatch.setattr(S.judge, "read_labels", lambda p: [{"item_id": k, "label": v} for k, v in labels.items()])
    monkeypatch.setattr(S.judge, "items_of", lambda d: items)
    monkeypatch.setattr(S.judge.export, "load_run", lambda p: None)
    S.main([str(tmp_path / "run"), str(tmp_path / "hand")])
    assert capsys.readouterr().out == "written\n"
    key = rows(S.key_path(tmp_path / "hand"))
    assert any(r["pool"] == "rare_yes" for r in key)                        # the rule did fire, so the test means something
    assert sorted(p.name for p in (tmp_path / "hand").iterdir()) == ["hand-ends.csv", "hand-reasons.csv"]
    for name in ("hand-ends.csv", "hand-reasons.csv"):
        got = rows(tmp_path / "hand" / name)
        nums = [int(r["hid"][1:]) for r in got]
        assert len(set(nums)) == len(nums) and all(10000 <= n < 100000 for n in nums)
        assert sorted(nums) != list(range(min(nums), min(nums) + len(nums)))  # not a numbering that ends at the count
        assert all(set(r) == {"hid", "text", "label"} for r in got)


def test_every_item_of_a_kind_still_gets_distinct_ids(tmp_path):
    """GUARD: the --all pile (thousands of items) still gets one id each."""
    items = [{"item_id": f"r:c{k}:3", "task": "J1", "text": "a reason", "model": "gpt-6-luna", "group": 1, "kind": "impossible", "n": 3}
             for k in range(6000)]
    S.write(S.everything(items, "J1"), tmp_path / "all")
    hid = [r["hid"] for r in rows(tmp_path / "all" / "hand-reasons.csv")]
    assert len(hid) == 6000 == len(set(hid))


# ------------------------------------------------------------------------------------------ 7. Opus M4 / Sonnet MN-4: Haiku price
def test_the_haiku_price_is_confirmed_from_anthropics_own_pricing_page():
    import cost
    h = cost.PRICES["claude-haiku-5-5"]
    assert (h["in"], h["out"], h["read"], h["write"]) == (0.10, 0.50, 0.01, 0.125)
    assert "CONFIRM" not in h["src"] and "platform.claude.com/docs/en/about-claude/pricing" in h["src"] and "16 Dec 2026" in h["src"]
    assert "CONFIRM on build day" not in (ROOT / "cost.py").read_text()


def test_readme_says_to_compare_spend_with_both_dashboards_after_block_1():
    text = (ROOT / "README.md").read_text()
    assert "After block 1" in text and "--status" in text and "dashboards" in text


# ------------------------------------------------------------------------------------------ 8. Opus M3: the kit's own folder path
def test_scrub_takes_out_the_kits_own_folder():
    for kit in {str(ROOT), str(Path(__file__).absolute().parent.parent)}:
        text = f"OSError: [Errno 28] No space left on device: '{kit}/results/full-r1/chats/x_a1.jsonl'"
        got = scrub(text)
        assert kit not in got and "'<kit>/results/full-r1/chats/x_a1.jsonl'" in got
    assert scrub(f"{Path.home()}/x") == "~/x"                                                  # GUARD: the home folder as before
    assert scrub("key sk-abcdefghijklmnop") == "key sk-[redacted]"                            # GUARD: key fragments as before


def test_readme_says_to_scan_the_run_folder_before_publishing_it():
    text = (ROOT / "README.md").read_text()
    assert "tools/scan_publish.py results/full-r1" in text
    import scan_publish
    assert scan_publish.PATH.search("/" + "mnt/volume/home-x/kit/results")    # GUARD: the scan catches such a path (built, so this file passes the scan)


# ------------------------------------------------------------------------------------------ 9-10. Sonnet MN-5, MN-6: stale text
def test_stale_text_is_gone():
    assert "NOT confirmed" not in (ROOT / "vt" / "models.py").read_text()
    readme = (ROOT / "README.md").read_text()
    assert "kit frozen before the first full run;" not in readme
    assert "made by the author at publish time" in readme
    cff = ROOT / "CITATION.cff"
    if cff.exists():                                                   # only the public repository has one
        assert 'date-released: "2026-12-16"' in cff.read_text()


def test_readme_says_linux_or_macos():
    assert "Linux or macOS" in (ROOT / "README.md").read_text()


# ------------------------------------------------------------------------------------------ 1, 5, 11, 12. DEVIATIONS
def test_deviations_32_to_34_and_the_corrected_31():
    text = (ROOT / "DEVIATIONS.md").read_text()
    for n, words in ((32, "J1 when kappa cannot be calculated"), (33, "Small corrections, 16 December 2026"),
                     (34, "no thinking summaries will come back")):
        assert re.search(rf"^## {n} · .*{re.escape(words)}", text, re.M), n
    d31 = text.split("## 31 ·")[1].split("## 32 ·")[0]
    assert "is meant to move only" in d31 and "0 of the 30 moved into or out of Itself" in d31
    assert "The sentence only moves reasons between" not in d31
    assert "14cdf8cf61db2960d0e02b5db395246924cec4af211816f576f4423ae65312e2" in d31          # the hashes are unchanged
    assert "Lone surrogates" in text.split("## 33 ·")[1] and "(DEVIATIONS 32)" in (ROOT / "analysis" / "README.md").read_text()
