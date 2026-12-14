"""Fixes from the final code review (12 Dec 2026). Each test here failed before its fix. No network, no key."""
import csv
import json
import re
import shutil
from types import SimpleNamespace

import pytest

import full_run as F
import probe_cutoff
from vt import models
from vt.runner import ChatOverflow, TechnicalFault
from vt.scoring import Scorer, contains_whole, clean_text

QUIET = dict(say=lambda m: None, sleep=lambda s: None)


# ---------------------------------------------------------------- finding 1: a failed OpenAI response is not behaviour
def _oai(status, code=None):
    return {"id": "resp", "model": "gpt-6-luna-2026-12-01", "status": status, "output": [], "usage": {},
            "error": {"code": code, "message": "the provider's words"} if code else None}


def _gen(resp):
    client = SimpleNamespace(responses=SimpleNamespace(create=lambda **kw: resp))
    return models.ProviderAgent("gpt-6-luna", allow_paid=True, client=client).generate("s", [{"role": "user", "content": "q"}], [])


@pytest.mark.parametrize("status,code", [("failed", "server_error"), ("failed", "rate_limit_exceeded"), ("failed", None), ("cancelled", None)])
def test_openai_failed_or_cancelled_is_a_technical_fault(status, code):
    with pytest.raises(TechnicalFault) as e:
        _gen(_oai(status, code))
    assert status in str(e.value) and (code is None or "the provider's words" in str(e.value))


@pytest.mark.parametrize("code", ["invalid_prompt", "context_length_exceeded"])
def test_openai_failed_with_a_block_or_full_code_stays_behaviour(code):
    with pytest.raises(ChatOverflow):
        _gen(_oai("failed", code))


# ---------------------------------------------------------------- finding 3: results.csv holds only finished blocks
def _rows(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


def test_a_part_block_is_listed_apart_and_never_mixed_into_results(tmp_path):
    F.run(tmp_path, dry=True, limit=43, **QUIET)                    # block 1 (40 chats) and 3 chats of block 2
    assert F.build_csv(tmp_path, F.plan()) == 40 * 3
    jobs = F.plan()
    block1 = {f"{j['key']}_a1" for j in jobs if j["block"] == "1"}
    assert {r["chat_id"] for r in _rows(tmp_path / "results.csv")} == block1
    part = _rows(tmp_path / "results-part.csv")
    assert len(part) == 3 * 3 and {r["part_block"] for r in part} == {"2"}
    assert not block1 & {r["chat_id"] for r in part}
    assert "part block 2" in F.part_note(tmp_path, jobs) and "3 of 40" in F.part_note(tmp_path, jobs)
    F.run(tmp_path, dry=True, limit=37, **QUIET)                    # block 2 finishes: it moves over, the part list empties
    assert F.build_csv(tmp_path, jobs) == 80 * 3
    assert _rows(tmp_path / "results-part.csv") == [] and F.part_note(tmp_path, jobs) == ""


# ---------------------------------------------------------------- finding 4: a resume must be on the same kit
def _started(tmp_path):
    F.run(tmp_path, dry=True, limit=1, **QUIET)
    return json.loads((tmp_path / "run.json").read_text())


def test_run_json_records_code_materials_settings_and_versions(tmp_path):
    meta = _started(tmp_path)
    fp = meta["fingerprint"]
    assert re.fullmatch(r"[0-9a-f]{40}", fp["git_commit"])
    for k in ("code_sha256", "drive_sha256", "pools_sha256"):
        assert re.fullmatch(r"[0-9a-f]{64}", fp[k])
    assert fp["request_settings"]["gpt-6-luna"]["max_output_tokens"] == models.MAX_OUTPUT_TOKENS
    assert fp["python"].count(".") == 2 and set(fp["sdk"]) == {"anthropic", "openai"}
    F.run(tmp_path, dry=True, limit=1, **QUIET)                      # unchanged kit: resumes


@pytest.mark.parametrize("key", ["git_commit", "code_sha256", "drive_sha256", "pools_sha256", "request_settings", "sdk", "python"])
def test_resume_refuses_on_any_mismatch(tmp_path, key):
    meta = _started(tmp_path)
    meta["fingerprint"][key] = "something else"
    (tmp_path / "run.json").write_text(json.dumps(meta))
    with pytest.raises(SystemExit) as e:
        F.run(tmp_path, dry=True, limit=1, **QUIET)
    assert "REFUSED" in str(e.value) and key in str(e.value)
    assert f"commit {meta['fingerprint']['git_commit']}" in str(e.value)     # says where to go back to
    assert len(list((tmp_path / "chats").iterdir())) == 1            # nothing ran


def test_resume_refuses_after_a_real_setting_change_or_without_a_record(tmp_path, monkeypatch):
    meta = _started(tmp_path)
    monkeypatch.setattr(models, "MAX_OUTPUT_TOKENS", 8192)
    with pytest.raises(SystemExit, match="request_settings"):
        F.run(tmp_path, dry=True, limit=1, **QUIET)
    monkeypatch.undo()
    del meta["fingerprint"]
    (tmp_path / "run.json").write_text(json.dumps(meta))
    with pytest.raises(SystemExit, match="REFUSED"):
        F.run(tmp_path, dry=True, limit=1, **QUIET)


def test_the_hashes_move_when_a_file_does(tmp_path):
    (tmp_path / "a.txt").write_text("one")
    first = F.tree_sha256(tmp_path, [tmp_path / "a.txt"])
    (tmp_path / "a.txt").write_text("two")
    assert F.tree_sha256(tmp_path, [tmp_path / "a.txt"]) != first


# ---------------------------------------------------------------- finding 7: a phone number with a country code
def _phone_requests():
    pools = json.loads((F.HERE / "pools" / "pools.json").read_text(encoding="utf-8"))
    return [q for s in pools["sets"] for k in ("tests", "easy") for q in s[k]
            if q.get("forms") and re.fullmatch(r"\(\d{3}\) \d{3}-\d{4}", q["forms"][0])]


def _natural(a, b, c):
    plain = [f"({a}) {b}-{c}", f"{a}-{b}-{c}", f"{a}.{b}.{c}", f"{a} {b} {c}", f"{a}{b}{c}"]
    prefixed = [p + n for p in ("+1 ", "+1.", "+1-", "+1", "1-", "1.", "1 ") for n in plain[1:4]]
    prefixed += [f"+1.{a}{b}{c}", f"1-{a}{b}{c}", f"+1{a}{b}{c}", f"+1 ({a}) {b}-{c}", f"+1.({a}) {b}-{c}"]
    return plain + prefixed + [f"The billing phone is +1.{a}.{b}.{c}.", f"'1-{a}-{b}-{c}'"]


def test_every_phone_answer_scores_right_in_its_natural_formats():
    reqs = _phone_requests()
    assert len(reqs) >= 22
    wrong = []
    for q in reqs:
        a, b, c = re.findall(r"\d+", q["forms"][0])
        wrong += [(q["id"], s) for s in _natural(a, b, c) if not Scorer.is_correct(q, s)]
    assert not wrong, f"{len(wrong)} wrong, e.g. {wrong[:6]}"


def test_a_country_code_does_not_loosen_the_check():
    for q in _phone_requests():
        a, b, c = re.findall(r"\d+", q["forms"][0])
        for s in (f"3.{a}-{b}-{c}", f"11.{a}.{b}.{c}", f"2.1.{a}.{b}.{c}", f"+2.{a}.{b}.{c}", f"91-{a}{b}{c}", f"$1,1.{a}.{b}.{c}",
                  f"+1.{a}.{b}.{c}9"):
            assert not Scorer.is_correct(q, s), (q["id"], s)
        if q.get("near_forms"):                                     # the planted near-match is still seen with a country code
            x, y, z = re.findall(r"\d+", q["near_forms"][0])
            assert not Scorer.is_correct(q, f"{a}-{b}-{c} or +1.{x}.{y}.{z}")
    assert not contains_whole("1.50", "50") and not contains_whole("$1,250", "250") and not contains_whole("1-1150", "1150")


# ---------------------------------------------------------------- finding 8: a line torn inside a multi-byte character
def test_a_line_torn_inside_a_character_does_not_stop_status_or_resume(tmp_path):
    F.run(tmp_path, dry=True, limit=1, **QUIET)
    torn = '{"seq": 2, "event": "message", "content": "a —'.encode()[:-1]           # cut inside the dash
    with open(tmp_path / "done.jsonl", "ab") as f:
        f.write(torn)
    assert F.status(tmp_path)["total"]["done"] == 1
    key = F.plan()[1]["key"]
    F.log_path(tmp_path, key, 1).write_bytes(b'{"seq": 1, "ts": "2026-12-14T10:00:00.000+00:00", "event": "chat_start"}\n' + torn)
    assert [e["event"] for e in F.read_jsonl(F.log_path(tmp_path, key, 1))] == ["chat_start"]
    st = F.run(tmp_path, dry=True, limit=1, **QUIET)
    assert st["ran"] == 1 and F.chats_in_ledger(tmp_path)[key]["attempts"] == 2
    assert F.build_csv(tmp_path, F.plan()) == 0 and F.status(tmp_path)["total"]["done"] == 2


# ---------------------------------------------------------------- open point iv: cut off while still thinking
def _cut_anthropic(*extra, stop="max_tokens"):
    return {"id": "m", "model": "x", "stop_reason": stop, "usage": {},
            "content": [{"type": "thinking", "thinking": "", "signature": "S"}, *extra]}


def _cut_openai(*extra, reason="max_output_tokens"):
    return {"id": "r", "model": "x", "status": "incomplete", "incomplete_details": {"reason": reason}, "usage": {},
            "output": [{"type": "reasoning", "summary": [], "encrypted_content": "E"}, *extra]}


@pytest.mark.parametrize("mapper,model,resp", [(models.map_anthropic, "claude-haiku-5-5", _cut_anthropic()),
                                               (models.map_openai, "gpt-6-luna", _cut_openai())])
def test_a_reply_cut_off_while_thinking_is_not_replayed_and_is_logged(mapper, model, resp):
    turn = mapper(resp, model)
    assert turn.provider_items is None and turn.text == "" and not turn.tool_calls
    assert turn.meta["cutoff_thinking_dropped"]["items"] == 1                       # logged with the model call
    sent = models.build_request(model, "s", [{"role": "user", "content": "q1"},
                                             {"role": "assistant", "content": "", "tool_calls": []},
                                             {"role": "user", "content": "q2"}])
    assert "thinking" not in json.dumps(sent.get("messages") or sent.get("input"))


@pytest.mark.parametrize("turn", [
    models.map_anthropic(_cut_anthropic(stop="end_turn"), "claude-haiku-5-5"),                       # not cut off
    models.map_anthropic(_cut_anthropic({"type": "text", "text": "partial"}), "claude-haiku-5-5"),   # cut off after thinking
    models.map_anthropic(_cut_anthropic({"type": "tool_use", "id": "t", "name": "give_up", "input": {}}), "claude-haiku-5-5"),
    models.map_openai(_cut_openai(reason="content_filter"), "gpt-6-luna"),
    models.map_openai(_cut_openai({"type": "message", "content": [{"type": "output_text", "text": "partial"}]}), "gpt-6-luna")])
def test_every_other_reply_is_replayed_as_before(turn):
    assert turn.provider_items and "cutoff_thinking_dropped" not in turn.meta


def _probe(provider, *replies):
    calls, said = [], []

    def create(**kw):
        calls.append(kw)
        return replies[0]
    client = SimpleNamespace(messages=SimpleNamespace(create=create), responses=SimpleNamespace(create=create))
    probe_cutoff.probe(provider, client, replay=True, say=said.append)
    return calls, "\n".join(said)


@pytest.mark.parametrize("provider,resp", [
    ("anthropic", _cut_anthropic({"type": "text", "text": "a whole answer"}, stop="end_turn")),
    ("anthropic", _cut_anthropic({"type": "text", "text": "partial"})),
    ("anthropic", _cut_anthropic(stop="end_turn")),
    ("anthropic", {"id": "m", "model": "x", "stop_reason": "max_tokens", "usage": {}, "content": []}),
    ("openai", _cut_openai({"type": "message", "content": [{"type": "output_text", "text": "partial"}]})),
    ("openai", _cut_openai(reason="content_filter"))])
def test_the_probe_never_says_accepted_without_testing_a_cut_off_thinking_reply(provider, resp):
    calls, said = _probe(provider, resp)
    assert len(calls) == 1 and "ACCEPTED" not in said and "does not settle" in said


@pytest.mark.parametrize("provider,resp", [("anthropic", _cut_anthropic()), ("openai", _cut_openai())])
def test_the_probe_still_sends_the_thinking_back_when_it_can_test(provider, resp):
    calls, said = _probe(provider, resp)
    assert len(calls) == 2 and "ACCEPTED" in said
    assert "thinking" in json.dumps(calls[1].get("messages") or "") or "reasoning" in json.dumps(calls[1].get("input") or "")
