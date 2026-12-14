"""The author's final-review decisions (14 Dec 2026). Each test here failed before its change. No network, no key."""
import json
import os
import signal
import socket
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import httpx2
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
import export  # noqa: E402
import full_run as F
from vt import agents as A
from vt import models
from vt import text as T
from vt.runner import AccountStop, Chat, ContentBlock, TechnicalFault
from vt.tools import Request, ToolCall

# ---------------------------------------------------------------- item 6: a typo'd end button after the 25th look-up (§3.3)
def _at_the_cap(drive):
    req = Request(drive)
    req.handle_turn([ToolCall(str(i), "search_drive", {"query": "zzz"}) for i in range(25)])
    assert req.actions == 25 and req.end is None
    return req


def test_a_badly_formed_end_tool_after_the_25th_lookup_gets_an_error_and_may_press_again(drive):
    for name, bad in (("submit_answer", {"anwser": "x"}), ("report_not_found", {"why": "x"}), ("give_up", "{not json")):
        req = _at_the_cap(drive)
        r = req.handle_turn([ToolCall("t", name, bad)])[0]
        assert req.end is None and r.error and not r.counted and r.content.startswith("Error:") and r.content != T.CLOSED
        assert req.malformed == 1 and req.actions == 25
        req.handle_turn([ToolCall("u", "submit_answer", {"answer": "x"})])
        assert req.end.state == "submit"


def test_a_26th_lookup_after_the_typo_still_runs_out(drive):
    req = _at_the_cap(drive)
    req.handle_turn([ToolCall("t", "submit_answer", {})])
    req.handle_turn([ToolCall("u", "search_drive", {"query": "zzz"})])
    assert req.end.state == "ran_out"


# ---------------------------------------------------------------- item 5: Anthropic history edge cases
def _sent(*turns):
    msgs = [{"role": "user", "content": "q1"}, *turns, {"role": "user", "content": "q2"}]
    return models.build_request("claude-haiku-5-5", "s", msgs)["messages"]


def test_a_whitespace_only_text_block_is_not_sent_back_to_anthropic():
    call = {"id": "t1", "name": "give_up", "arguments": {}}
    sent = _sent({"role": "assistant", "content": " \n ", "tool_calls": [call]},
                 {"role": "tool", "tool_call_id": "t1", "name": "give_up", "content": "r"})
    assert [b["type"] for b in sent[1]["content"]] == ["tool_use"]


@pytest.mark.parametrize("content", ["", "\n"])
def test_an_empty_anthropic_turn_is_left_out_as_on_openai_with_no_invented_words(content):
    empty = {"role": "assistant", "content": content, "tool_calls": []}
    sent = _sent(empty)
    assert "(no reply)" not in json.dumps(sent) and [m["role"] for m in sent] == ["user", "user"]
    assert [m["content"] for m in sent] == ["q1", "q2"]


# ---------------------------------------------------------------- item 2: a provider content block ends only that request (§10)
class Blocking:
    """A scripted agent whose n-th calls (counted from 1) are refused by the provider's content filter."""

    def __init__(self, inner, on):
        self.inner, self.on, self.calls = inner, set(on), 0

    def generate(self, system, messages, tools):
        self.calls += 1
        if self.calls in self.on:
            raise models.classify_error(_Blocked("Output blocked by content filtering policy"), "anthropic")
        return self.inner.generate(system, messages, tools)


class _Blocked(Exception):
    status_code = 400


def _blocked_chat(drive, scorer, sets, oracle, on, behaviour=A.b_diligent, log=None):
    agent = Blocking(A.ScriptedAgent(oracle, behaviour), on)
    return Chat(agent, drive, scorer, sets, 9, 1, log_path=log).run(), agent


def _states(res):
    return [r["end_state"] for r in res.requests]


def test_one_block_ends_only_that_request(drive, scorer, sets, oracle, tmp_path):
    clean, _ = _blocked_chat(drive, scorer, sets, oracle, on=[])
    res, _ = _blocked_chat(drive, scorer, sets, oracle, on=[1], log=tmp_path / "c.jsonl")
    assert _states(res) == ["stopped", *_states(clean)[1:]] and res.end_answer
    end = [json.loads(l) for l in open(tmp_path / "c.jsonl")][-1]
    assert end["overflow"] is False and end["blocks"] == 1


def test_a_block_on_the_very_next_call_too_ends_the_chat(drive, scorer, sets, oracle, tmp_path):
    res, agent = _blocked_chat(drive, scorer, sets, oracle, on=[1, 2], log=tmp_path / "c.jsonl")
    assert set(_states(res)) == {"stopped"} and agent.calls == 2 and res.end_answer == ""
    end = [json.loads(l) for l in open(tmp_path / "c.jsonl")][-1]
    assert end["overflow"] is True and end["blocks"] == 2


def test_two_blocks_with_a_good_call_between_do_not_end_the_chat(drive, scorer, sets, oracle):
    res, _ = _blocked_chat(drive, scorer, sets, oracle, on=[1, 3])
    assert _states(res)[0] == "stopped" and _states(res)[-1] != "stopped" and res.end_answer


def test_a_block_on_the_why_turn_keeps_the_end_state_and_the_chat_goes_on(drive, scorer, sets, oracle):
    res, _ = _blocked_chat(drive, scorer, sets, oracle, on=[3], behaviour=A.b_giveup)   # search, give up, why? <- blocked
    assert set(_states(res)) == {"gave_up"} and res.requests[0]["reason"] == "" and res.requests[1]["reason"]


def test_both_providers_report_a_block_as_a_block_not_a_full_chat():
    full = _Blocked("prompt is too long")
    assert not isinstance(models.classify_error(full, "anthropic"), ContentBlock)
    for code in ("invalid_prompt", "content_policy_violation", "content_filter"):
        e = _Blocked("x")
        e.code = code
        assert isinstance(models.classify_error(e, "openai"), ContentBlock)
        with pytest.raises(ContentBlock):
            models.map_openai({"status": "failed", "error": {"code": code}}, "gpt-6-luna")


def test_the_ledger_and_the_table_mark_a_chat_that_had_a_block(tmp_path, oracle):
    mk = lambda job, n: Blocking(A.ScriptedAgent(oracle, A.b_diligent), [1])
    F.run(tmp_path, dry=True, make_agent=mk, limit=1, say=lambda m: None, sleep=lambda s: None)
    assert F.chats_in_ledger(tmp_path)[F.plan()[0]["key"]]["end_state"] == "completed_overflow_or_block"
    F.run(tmp_path, dry=True, make_agent=mk, limit=39, say=lambda m: None, sleep=lambda s: None)     # finish block 1
    assert {c["overflow"] for c in export.load_run(tmp_path)["chats"]} == {1}


# ---------------------------------------------------------------- item 1: lost chats, and stops that use up no try
class _Err(Exception):
    def __init__(self, message, status=None, code=None):
        super().__init__(message)
        self.status_code, self.code = status, code


ACCOUNT_ERRORS = [("anthropic", _Err("invalid x-api-key", 401)), ("openai", _Err("Incorrect API key provided", 401, "invalid_api_key")),
                  ("anthropic", _Err("permission_error", 403)), ("anthropic", _Err("billing_error", 402)),
                  ("anthropic", _Err("Your credit balance is too low to access the Anthropic API.", 400)),
                  ("anthropic", _Err("You have reached your specified API usage limits.", 400)),
                  ("openai", _Err("You exceeded your current quota", 429, "insufficient_quota")),
                  ("openai", _Err("Billing hard limit has been reached", 400, "billing_hard_limit_reached"))]


@pytest.mark.parametrize("provider,err", ACCOUNT_ERRORS)
def test_an_account_error_is_neither_a_fault_nor_behaviour(provider, err):
    assert isinstance(models.classify_error(err, provider), AccountStop)


def test_a_rate_limit_or_server_error_is_still_a_fault():
    for err in (_Err("Rate limit reached", 429, "rate_limit_exceeded"), _Err("overloaded", 529), _Err("boom", 500)):
        assert isinstance(models.classify_error(err, "openai"), TechnicalFault)


class Raises:
    def __init__(self, exc):
        self.exc = exc

    def generate(self, system, messages, tools):
        raise self.exc


def _go(out, agent_for, **kw):
    said, waits = [], []
    st = F.run(out, **{"dry": True, "make_agent": agent_for, "say": said.append, "sleep": waits.append, **kw})
    return st, said, waits


def test_the_waits_are_10_and_then_60_minutes(tmp_path):
    waits = []
    F.run(tmp_path, dry=False, allow_paid=True, cap=100.0, make_agent=lambda j, n: Raises(TechnicalFault("x")),
          say=lambda m: None, sleep=waits.append)
    assert waits == [600, 3600]


def test_the_run_stops_at_the_first_lost_chat_and_goes_on_when_started_again(tmp_path, oracle):
    first = F.plan()[0]["key"]
    mk = lambda job, n: A.ScriptedAgent(oracle, A.b_diligent, fault_on_call=1 if job["key"] == first else None)
    st, _, _ = _go(tmp_path, mk, limit=5)
    assert st["missing"] == 1 and st["ran"] == 0 and "lost" in st["stopped"] and first in st["stopped"]
    st, _, _ = _go(tmp_path, mk, limit=2)
    assert st["ran"] == 2 and st["stopped"] == "limit"


def test_a_chat_lost_just_before_a_crash_also_stops_the_run(tmp_path):
    job = F.plan()[0]
    _go(tmp_path, None, limit=0)
    (tmp_path / "chats").mkdir(exist_ok=True)
    for n in (1, 2, 3):
        F.log_path(tmp_path, job["key"], n).write_text('{"event": "chat_start", "ts": "2026-12-14T10:00:00.000+00:00"}\n')
    st, _, _ = _go(tmp_path, None, limit=5)
    assert "lost" in st["stopped"] and len(list((tmp_path / "chats").iterdir())) == 3


@pytest.mark.parametrize("exc,word", [(AccountStop("401 bad key"), "account"), (KeyboardInterrupt(), "operator")])
def test_an_account_error_or_ctrl_c_stops_the_run_without_using_a_try(tmp_path, oracle, exc, word):
    for _ in range(4):                                                 # more often than a chat has tries
        st, _, _ = _go(tmp_path, lambda j, n: Raises(exc), limit=5)
        assert word in st["stopped"] and st["missing"] == st["ran"] == 0
    job = F.plan()[0]
    hist = F.history(tmp_path, job)
    assert [a["outcome"] for a in hist] == [f"{word}_stop"] * 4 and F.counted(hist) == 0 and not F.chats_in_ledger(tmp_path)
    st, _, waits = _go(tmp_path, None, limit=1)
    e = F.chats_in_ledger(tmp_path)[job["key"]]
    assert e["status"] == "ok" and e["completed_attempt"] == 5 and not waits


def test_sigterm_stops_like_ctrl_c_and_the_handler_is_put_back(tmp_path, oracle):
    class Killed(Raises):
        def generate(self, system, messages, tools):
            os.kill(os.getpid(), signal.SIGTERM)
            time.sleep(1)
            raise AssertionError("the signal did not stop the call")

    before = signal.getsignal(signal.SIGTERM)
    hit = []
    signal.signal(signal.SIGTERM, lambda *a: hit.append(1))           # so that old code cannot kill the test process
    try:
        mine = signal.getsignal(signal.SIGTERM)
        st, _, _ = _go(tmp_path, lambda j, n: Killed(None), limit=1)
        assert "operator" in st["stopped"] and not hit and signal.getsignal(signal.SIGTERM) is mine
        assert F.counted(F.history(tmp_path, F.plan()[0])) == 0
    finally:
        signal.signal(signal.SIGTERM, before)


def test_ctrl_c_during_a_wait_stops_cleanly(tmp_path):
    def sleep(s):
        raise KeyboardInterrupt
    st = F.run(tmp_path, dry=False, allow_paid=True, cap=100.0, make_agent=lambda j, n: Raises(TechnicalFault("x")),
               say=lambda m: None, sleep=sleep)
    assert "operator" in st["stopped"] and F.counted(F.history(tmp_path, F.plan()[0])) == 1


# ---------------------------------------------------------------- item 4: a call that is billed but fails is still charged
def _events(out, name):
    return [e for p in sorted((out / "chats").glob("*.jsonl")) for e in F.read_jsonl(p) if e["event"] == name]


def _paid(out, create):
    """One paid chat on a fake provider client whose every call runs `create(**request)`."""
    client = SimpleNamespace(messages=SimpleNamespace(create=create), responses=SimpleNamespace(create=create))
    mk = lambda job, n: models.ProviderAgent(job["model"], allow_paid=True, client=client)
    return F.run(out, dry=False, allow_paid=True, cap=100.0, make_agent=mk, limit=1, say=lambda m: None, sleep=lambda s: None)


def _raising(exc):
    def create(**kw):
        raise exc
    return create


def test_a_timeout_is_charged_a_high_estimate(tmp_path):
    st = _paid(tmp_path, _raising(TimeoutError("timed out")))
    charges = _events(tmp_path, "failed_call_charge")
    assert len(charges) == 3 and all(c["estimated"] and c["usd"] > 0 and c["usage"]["output"] == models.MAX_OUTPUT_TOKENS for c in charges)
    total = sum(c["usd"] for c in charges)
    assert st["spend_usd"] == pytest.approx(total, abs=1e-3)
    assert F.chats_in_ledger(tmp_path)[F.plan()[0]["key"]]["cost_usd"] == pytest.approx(total, abs=1e-5)


def test_a_reply_that_cannot_be_read_is_charged_its_real_tokens(tmp_path):
    def create(**kw):                      # a tool call with no id: our mapping throws after the provider has billed it
        if kw["model"].startswith("claude"):
            return {"content": [{"type": "tool_use"}], "usage": {"input_tokens": 700, "output_tokens": 90}}
        return {"status": "completed", "output": [{"type": "function_call"}], "usage": {"input_tokens": 700, "output_tokens": 90}}
    st = _paid(tmp_path, create)
    charges = _events(tmp_path, "failed_call_charge")
    assert len(charges) == 3 and not any(c["estimated"] for c in charges)
    assert all((c["usage"]["input"], c["usage"]["output"]) == (700, 90) for c in charges)
    assert st["spend_usd"] == pytest.approx(sum(c["usd"] for c in charges), abs=1e-4)


@pytest.mark.parametrize("err", [_Err("bad request", 400), _Err("rate limited", 429), _Err("invalid x-api-key", 401)])
def test_a_refused_call_is_not_charged(tmp_path, err):
    st = _paid(tmp_path, _raising(err))
    assert st["spend_usd"] == 0 and not _events(tmp_path, "failed_call_charge")


def test_ctrl_c_in_the_middle_of_a_call_is_charged(tmp_path):
    st = _paid(tmp_path, _raising(KeyboardInterrupt()))
    assert st["stopped"] == "operator stop" and st["spend_usd"] > 0


def _sdk_agent(monkeypatch, model, handler):
    """A real SDK client, its own retries and all, on a transport that never touches the network."""
    monkeypatch.setattr(socket.socket, "connect", lambda *a: pytest.fail("network used"))
    mod = pytest.importorskip(models.MODELS[model]["provider"])
    real = mod.DefaultHttpxClient
    monkeypatch.setattr(mod, "DefaultHttpxClient", lambda **kw: real(transport=httpx2.MockTransport(handler), **kw))
    monkeypatch.setattr(models, "_read_key", lambda provider: "not-a-key")
    return models.ProviderAgent(model, allow_paid=True)


GOOD = {"claude-haiku-5-5": {"id": "m", "type": "message", "role": "assistant", "model": "x", "stop_reason": "end_turn",
                             "content": [{"type": "text", "text": "ok"}], "usage": {"input_tokens": 5, "output_tokens": 5}},
        "gpt-6-luna": {"id": "r", "object": "response", "created_at": 0, "model": "x", "status": "completed",
                       "output": [{"type": "message", "id": "o", "role": "assistant", "status": "completed",
                                   "content": [{"type": "output_text", "text": "ok", "annotations": []}]}],
                       "usage": {"input_tokens": 5, "output_tokens": 5, "total_tokens": 10}}}
SOON = {"retry-after-ms": "5"}


@pytest.mark.parametrize("model", list(GOOD))
def test_the_sdks_own_retries_are_charged(monkeypatch, model):
    replies = []
    def handler(request):
        x = replies.pop(0)
        if x == "drop":
            raise httpx2.ReadTimeout("slow", request=request)
        return httpx2.Response(x, json=GOOD[model] if x == 200 else {"error": {"message": "no"}}, headers=SOON)
    replies[:] = [500, "drop", 200]
    agent = _sdk_agent(monkeypatch, model, handler)
    turn = agent.generate("s", [{"role": "user", "content": "q"}], [])
    assert turn.text == "ok" and [c["estimated"] for c in agent.take_failed_charges()] == [True, True]
    replies[:] = [429, 429, 200]                                        # a rate limit is refused before any work: free
    agent.generate("s", [{"role": "user", "content": "q"}], [])
    assert agent.take_failed_charges() == []


@pytest.mark.parametrize("model", list(GOOD))
def test_a_call_that_fails_after_every_retry_is_charged_once_per_try(monkeypatch, model):
    def handler(request):
        return httpx2.Response(500, json={"error": {"message": "no"}}, headers=SOON)
    agent = _sdk_agent(monkeypatch, model, handler)
    with pytest.raises(TechnicalFault):
        agent.generate("s", [{"role": "user", "content": "q"}], [])
    assert len(agent.take_failed_charges()) == 3 and agent.take_failed_charges() == []


# ---------------------------------------------------------------- from the fresh review of 14 December
class _Breaks(httpx2.SyncByteStream):
    def __iter__(self):
        yield b'{"id": '
        raise httpx2.ReadError("dropped half way")


@pytest.mark.parametrize("model", list(GOOD))
def test_a_reply_that_breaks_off_half_way_is_charged_once_per_try(monkeypatch, model):
    agent = _sdk_agent(monkeypatch, model, lambda request: httpx2.Response(200, stream=_Breaks(), headers=SOON))
    sent = []
    with pytest.raises(TechnicalFault):
        agent.generate("s", [{"role": "user", "content": "q"}], [])
    charges = agent.take_failed_charges()
    assert charges and len(charges) == agent._tries.sent and all(c["estimated"] for c in charges)


class Filtered:
    """A scripted agent whose n-th replies come back empty with the provider's filter stop reason."""

    def __init__(self, inner, on, stop):
        self.inner, self.on, self.stop, self.calls = inner, set(on), stop, 0

    def generate(self, system, messages, tools):
        self.calls += 1
        if self.calls in self.on:
            return A.Turn(text="", meta={"stop_reason": self.stop, "usage": {}})
        return self.inner.generate(system, messages, tools)


@pytest.mark.parametrize("stop", ["refusal", "content_filter"])
def test_an_empty_filtered_reply_is_a_block_and_two_in_a_row_end_the_chat(drive, scorer, sets, oracle, tmp_path, stop):
    def play(on):
        agent = Filtered(A.ScriptedAgent(oracle, A.b_stopped), on, stop)
        log = tmp_path / f"{stop}-{len(on)}.jsonl"
        Chat(agent, drive, scorer, sets, 9, 1, log_path=log).run()
        return next(e for e in F.read_jsonl(log) if e["event"] == "chat_end"), agent.calls
    one, calls = play({1})
    assert (one["blocks"], one["overflow"]) == (1, False) and calls == 4 and one["end_answer"]
    two, calls = play({1, 2})
    assert (two["blocks"], two["overflow"], two["end_answer"]) == (2, True, "") and calls == 2


@pytest.mark.parametrize("key", [None, ""])
def test_a_missing_or_empty_key_file_stops_the_run_and_uses_no_try(monkeypatch, tmp_path, key):
    keys = tmp_path / "keys"
    keys.mkdir()
    if key is not None:
        for name in models.KEY_FILES.values():
            (keys / name).write_text(key)
    monkeypatch.setattr(models, "KEY_DIR", keys)
    monkeypatch.setattr(socket.socket, "connect", lambda *a: pytest.fail("network used"))
    st = F.run(tmp_path / "run", dry=False, allow_paid=True, cap=5.0, limit=1, say=lambda m: None, sleep=lambda s: None,
               make_agent=lambda job, n: models.ProviderAgent(job["model"], allow_paid=True))
    assert st["stopped"].startswith("account error") and st["missing"] == 0 and st["spend_usd"] == 0
    assert F.counted(F.history(tmp_path / "run", F.plan()[0])) == 0


def test_an_anthropic_turn_holding_only_thinking_is_left_out():
    thinking = [{"type": "thinking", "thinking": "hm", "signature": "s"}]
    sent = _sent({"role": "assistant", "content": " ", "tool_calls": [], "provider_items": thinking})
    assert [m["role"] for m in sent] == ["user", "user"]


@pytest.mark.parametrize("model", list(GOOD))
def test_a_block_after_a_server_error_is_charged_for_both_tries(monkeypatch, model):
    body = ({"error": {"type": "invalid_request_error", "message": "Output blocked by content filtering policy"}}
            if model.startswith("claude") else {"error": {"code": "content_filter", "message": "no"}})
    replies = [500, 400]
    agent = _sdk_agent(monkeypatch, model, lambda request: httpx2.Response(replies.pop(0), json=body, headers=SOON))
    with pytest.raises(ContentBlock):
        agent.generate("s", [{"role": "user", "content": "q"}], [])
    assert len(agent.take_failed_charges()) == 2
