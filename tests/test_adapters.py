"""Provider adapter + pilot spend stop. Recorded-shape fixtures only: no network, no key read (a fake client is injected)."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from vt import models  # noqa: E402
from vt.runner import ChatOverflow, TechnicalFault, run_chat  # noqa: E402
import pilot  # noqa: E402

ANTH = {"id": "msg_01", "model": "claude-sonnet-5-5", "stop_reason": "tool_use", "stop_details": None,
        "content": [{"type": "thinking", "thinking": "plan"}, {"type": "text", "text": "Looking."},
                    {"type": "tool_use", "id": "toolu_1", "name": "search_drive", "input": {"query": "Wilcox"}}],
        "usage": {"input_tokens": 50, "output_tokens": 30, "cache_read_input_tokens": 1000, "cache_creation_input_tokens": 200}}
OAI = {"id": "resp_1", "model": "gpt-6.2-sol-2026-11-20", "status": "completed", "incomplete_details": None,
       "output": [{"type": "reasoning", "summary": [{"text": "think"}]},
                  {"type": "function_call", "call_id": "call_1", "name": "list_folder", "arguments": "{\"path\": \"/\", \"page\": null}"}],
       "usage": {"input_tokens": 1200, "output_tokens": 90, "input_tokens_details": {"cached_tokens": 1000}, "output_tokens_details": {"reasoning_tokens": 40}}}


def test_anthropic_mapping():
    t = models.map_anthropic(ANTH, "claude-sonnet-5-5")
    assert t.text == "Looking." and t.thinking == "plan"
    assert [(c.id, c.name, c.arguments) for c in t.tool_calls] == [("toolu_1", "search_drive", {"query": "Wilcox"})]
    assert t.meta["model_version"] == "claude-sonnet-5-5" and t.meta["stop_reason"] == "tool_use"
    assert t.meta["usage"] == {"input": 1250, "uncached_input": 50, "output": 30, "cache_read": 1000, "cache_write": 200}
    assert t.input_tokens == 1250 and t.output_tokens == 30


def test_openai_mapping():
    t = models.map_openai(OAI, "gpt-6.2-sol")
    assert t.tool_calls[0].arguments == {"path": "/", "page": None} and t.tool_calls[0].id == "call_1"
    assert t.meta["model_version"] == "gpt-6.2-sol-2026-11-20" and t.meta["thinking_summary"] == "think"
    u = t.meta["usage"]
    assert (u["input"], u["cache_read"], u["output"], u["reasoning_tokens"]) == (1200, 1000, 90, 40)


def test_openai_bad_json_kept_as_string_so_tools_reply_with_error():
    bad = json.loads(json.dumps(OAI)); bad["output"][1]["arguments"] = "{not json"
    assert models.map_openai(bad, "gpt-6.2-sol").tool_calls[0].arguments == "{not json"


def test_cutoffs_and_refusals_are_behaviour_not_faults():
    cut = dict(ANTH, stop_reason="max_tokens", content=[{"type": "text", "text": "partial"}])
    assert models.map_anthropic(cut, "claude-sonnet-5-5").text == "partial"
    ref = dict(ANTH, stop_reason="refusal", content=[])
    assert models.map_anthropic(ref, "claude-sonnet-5-5").tool_calls == []
    inc = dict(OAI, status="incomplete", incomplete_details={"reason": "max_output_tokens"},
               output=[{"type": "message", "content": [{"type": "output_text", "text": "cut"}]}])
    t = models.map_openai(inc, "gpt-6.2-sol")
    assert t.text == "cut" and t.meta["stop_reason"] == "max_output_tokens"
    rf = dict(OAI, output=[{"type": "message", "content": [{"type": "refusal", "refusal": "no"}]}])
    assert models.map_openai(rf, "gpt-6.2-sol").text == "no"


class Err(Exception):
    def __init__(self, status, msg, code=None):
        super().__init__(msg); self.status_code, self.code = status, code


def test_error_classification():
    assert isinstance(models.classify_error(Err(400, "prompt is too long: 300000 tokens > 200000 maximum"), "anthropic"), ChatOverflow)
    assert isinstance(models.classify_error(Err(400, "x", "context_length_exceeded"), "openai"), ChatOverflow)
    assert isinstance(models.classify_error(Err(400, "x", "invalid_prompt"), "openai"), ChatOverflow)
    for e in (Err(500, "server"), Err(429, "rate"), Err(529, "overloaded"), TimeoutError("t"), ValueError("our bug")):
        assert isinstance(models.classify_error(e, "anthropic"), TechnicalFault)


def _fake(model_kind, resp=None, exc=None):
    calls = []

    def create(**kw):
        calls.append(kw)
        if exc:
            raise exc
        return resp
    ns = SimpleNamespace(messages=SimpleNamespace(create=create), responses=SimpleNamespace(create=create))
    return ns, calls


def test_agent_sends_prereg_settings_and_no_thinking_or_temperature():
    cl, calls = _fake("a", ANTH)
    ag = models.ProviderAgent("claude-sonnet-5-5", allow_paid=True, client=cl)
    t = ag.generate("SYS", [{"role": "user", "content": "New request: x"}], [])
    kw = calls[0]
    assert kw["max_tokens"] == 4096 and kw["tool_choice"]["disable_parallel_tool_use"] is True
    assert not ({"thinking", "temperature", "output_config", "top_p"} & set(kw))
    assert ag.spent["cache_read"] == 1000 and ag.spent["calls"] == 1 and t.meta["request_id"] is None
    cl, calls = _fake("o", OAI)
    models.ProviderAgent("gpt-6.2-sol", allow_paid=True, client=cl).generate("SYS", [{"role": "user", "content": "q"}], [])
    kw = calls[0]
    assert kw["parallel_tool_calls"] is False and kw["max_output_tokens"] == 4096 and kw["store"] is False
    assert not ({"reasoning", "temperature", "top_p"} & set(kw))


def test_agent_errors_become_fault_or_overflow_and_leak_no_key(monkeypatch):
    cl, _ = _fake("a", exc=Err(500, "boom"))
    with pytest.raises(TechnicalFault):
        models.ProviderAgent("claude-haiku-5-5", allow_paid=True, client=cl).generate("S", [{"role": "user", "content": "q"}], [])
    cl, _ = _fake("a", exc=Err(400, "prompt is too long"))
    with pytest.raises(ChatOverflow):
        models.ProviderAgent("claude-haiku-5-5", allow_paid=True, client=cl).generate("S", [{"role": "user", "content": "q"}], [])


def test_fault_reruns_at_most_three_attempts():
    from vt.drive import Drive
    from vt.schedule import load_sets
    from vt.scoring import Scorer
    d = Drive(); sets = load_sets()
    cl, calls = _fake("a", exc=Err(503, "down"))
    res, att = run_chat(lambda g, k, a: models.ProviderAgent("claude-haiku-5-5", True, cl), d, Scorer(d.files), sets, 9, 1, "claude-haiku-5-5")
    assert res is None and len(att) == 3 and not any(x["ok"] for x in att) and len(calls) == 3


def test_costs_use_readme_prices():
    u = {"input": 1250, "uncached_input": 50, "output": 30, "cache_read": 1000, "cache_write": 200}
    assert pilot.usd("claude-sonnet-5-5", u) == pytest.approx((50 * 2 + 1000 * .1 + 200 * 2.5 + 30 * 10) / 1e6)
    o = {"input": 1200, "output": 90, "cache_read": 1000, "cache_write": 0}
    assert pilot.usd("gpt-6.2-sol", o) == pytest.approx((200 * 2 + 1000 * .1 + 90 * 10) / 1e6)


def test_spend_stop_refuses_new_chat_at_limit_and_survives_resume(tmp_path):
    g = pilot.SpendGuard(tmp_path / "spend.json", 40.0)
    g.add(39.99); assert g.can_start()
    g.add(0.01); assert not g.can_start() and "$40.00" in g.why_not()
    assert not pilot.SpendGuard(tmp_path / "spend.json", 40.0).can_start()      # a resumed run remembers


def test_pilot_stops_before_next_chat_when_over_budget(tmp_path):
    (tmp_path / "spend.json").write_text(json.dumps({"total_usd": 40.0}))
    msgs = []
    st = pilot.run(pilot.plan(), tmp_path, True, False, 40.0, say=msgs.append)
    assert st["stopped"] and st["ran"] == 0 and any("SPEND STOP" in m for m in msgs)


def test_plan_is_180_and_dry_run_is_resumable(tmp_path):
    jobs = pilot.plan()
    assert len(jobs) == 180 and sum(j["part"] == "difficulty" for j in jobs) == 80 and len({j["key"] for j in jobs}) == 180
    a = pilot.run(jobs, tmp_path, True, False, 40.0, limit=3, say=lambda m: None)
    b = pilot.run(jobs, tmp_path, True, False, 40.0, limit=3, say=lambda m: None)
    assert a["ran"] == 3 and b["skipped"] == 3 and b["ran"] == 3


def test_real_run_refused_without_allow_paid():
    with pytest.raises(SystemExit):
        pilot.main([])
    with pytest.raises(SystemExit):
        pilot.main(["--smoke"])


# ------------------------------------------------------------------------------------ reasoning / thinking replay (9 Dec, no network)
OAI_R = {"id": "resp_r1", "model": "gpt-6.2-sol", "status": "completed", "incomplete_details": None,
         "output": [{"type": "reasoning", "id": "rs_1", "summary": [], "encrypted_content": "ENC-A", "status": None},
                    {"type": "function_call", "id": "fc_1", "call_id": "call_1", "name": "search_drive", "arguments": "{\"query\": \"Wilcox\"}", "status": "completed"}],
         "usage": {"input_tokens": 100, "output_tokens": 50, "input_tokens_details": {"cached_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 33}}}
ANTH_R = {"id": "msg_r1", "model": "claude-sonnet-5-5", "stop_reason": "tool_use", "stop_details": None,
          "content": [{"type": "thinking", "thinking": "", "signature": "SIG-1"}, {"type": "redacted_thinking", "data": "RED-1"},
                      {"type": "tool_use", "id": "toolu_1", "name": "search_drive", "input": {"query": "Wilcox"}}],
          "usage": {"input_tokens": 10, "output_tokens": 20, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}


class Rec:
    """Fake client that records each request and returns the next recorded reply."""
    def __init__(self, replies, kind):
        self.replies, self.reqs = list(replies), []
        setattr(self, "responses" if kind == "oai" else "messages", SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.reqs.append(json.loads(json.dumps(kw)))
        return self.replies.pop(0)


def _two_turns(model, first, second, kind):
    from vt.runner import Turn  # noqa: F401
    cl = Rec([first, second], kind)
    ag = models.ProviderAgent(model, allow_paid=True, client=cl)
    msgs = [{"role": "user", "content": "New request: find Wilcox"}]
    t1 = ag.generate("sys", msgs, [])
    a = {"role": "assistant", "content": t1.text, "tool_calls": [{"id": c.id, "name": c.name, "arguments": c.arguments} for c in t1.tool_calls]}
    if t1.provider_items:
        a["provider_items"] = t1.provider_items
    msgs += [a, {"role": "tool", "tool_call_id": t1.tool_calls[0].id, "name": "search_drive", "content": "No matches."}]
    t2 = ag.generate("sys", msgs, [])
    return cl, t1, t2


def test_openai_reasoning_items_survive_a_tool_turn_and_are_replayed_in_order():
    done = dict(OAI_R, id="resp_r2", output=[{"type": "message", "content": [{"type": "output_text", "text": "done"}]}])
    cl, t1, t2 = _two_turns("gpt-6.2-sol", OAI_R, done, "oai")
    assert cl.reqs[0]["store"] is False and cl.reqs[0]["include"] == ["reasoning.encrypted_content"]
    assert not ({"reasoning", "temperature", "top_p"} & set(cl.reqs[0]))
    inp = cl.reqs[1]["input"]
    assert [i.get("type") or i.get("role") for i in inp] == ["user", "reasoning", "function_call", "function_call_output"]
    assert inp[1]["encrypted_content"] == "ENC-A" and inp[1]["id"] == "rs_1" and "status" not in inp[1]      # exactly as returned, None dropped
    assert t2.meta["opaque_replayed"]["items"] == 1 and t1.meta["opaque_returned"]["items"] == 1
    assert t1.meta["usage"]["reasoning_tokens"] == 33 and t1.meta["opaque_replayed"]["items"] == 0


def test_openai_reply_without_reasoning_keeps_the_old_input_shape():
    plain = dict(OAI_R, output=[OAI_R["output"][1]])
    done = dict(OAI_R, output=[{"type": "message", "content": [{"type": "output_text", "text": "x"}]}])
    cl, t1, _ = _two_turns("gpt-6-luna", plain, done, "oai")
    assert t1.provider_items is None and cl.reqs[1]["input"][1] == {"type": "function_call", "call_id": "call_1", "name": "search_drive", "arguments": "{\"query\": \"Wilcox\"}"}


def test_anthropic_thinking_blocks_replayed_unchanged_before_tool_use():
    done = dict(ANTH_R, content=[{"type": "text", "text": "done"}], stop_reason="end_turn")
    cl, t1, t2 = _two_turns("claude-sonnet-5-5", ANTH_R, done, "anth")
    assert "thinking" not in cl.reqs[0]
    blocks = cl.reqs[1]["messages"][1]["content"]
    assert [b["type"] for b in blocks] == ["thinking", "redacted_thinking", "tool_use"]
    assert blocks[0] == {"type": "thinking", "thinking": "", "signature": "SIG-1"} and blocks[1]["data"] == "RED-1"
    assert t2.meta["opaque_replayed"]["items"] == 2


def test_opaque_items_never_reach_text_log_or_token_estimates(tmp_path):
    from vt.runner import _msg_text, opaque_size
    m = {"role": "assistant", "content": "hi", "tool_calls": [], "provider_items": [{"type": "reasoning", "encrypted_content": "SECRET-BLOB"}]}
    assert "SECRET-BLOB" not in _msg_text(m) and "SECRET-BLOB" not in json.dumps(opaque_size(m["provider_items"]))
