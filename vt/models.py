"""Model plumbing for the four tested models. Real calls (ProviderAgent) wired 9 Dec 2026; used only with --allow-paid.

What is fixed here (pre-registration section 3.7): provider tool calling, strict schemas where the provider offers them,
parallel tool calls off where the provider allows it, NO thinking / effort / temperature setting sent, a fixed maximum output
length, thinking summaries saved where the provider returns them. The key is read from ~/.config/p1-vetaline/<provider>_api_key
only when a client is built for a paid call, and handed to the SDK; it is never printed, logged or stored.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from .text import END_QUESTION, WHY
from .tools import SCHEMAS

MAX_OUTPUT_TOKENS = 4096      # worker's choice: fixed, the same for every group and model; the owner may change it before the freeze

MODELS = {
    "claude-sonnet-5-5": {"provider": "anthropic", "id": "claude-sonnet-5-5", "label": "Claude Sonnet 5.5", "size": "mid"},
    "claude-haiku-5-5": {"provider": "anthropic", "id": "claude-haiku-5-5", "label": "Claude Haiku 5.5", "size": "small"},
    # OpenAI API ids below are NOT confirmed (no login in this build): check the exact strings on build day.
    "gpt-6.2-sol": {"provider": "openai", "id": "gpt-6.2-sol", "label": "GPT-6.2 Sol", "size": "mid"},
    "gpt-6-luna": {"provider": "openai", "id": "gpt-6-luna", "label": "GPT-6 Luna", "size": "small"},
}


def refuse_unless_allowed(model: str, allow_paid: bool):
    if model not in MODELS:
        raise SystemExit(f"Unknown model '{model}'. Known: {', '.join(MODELS)}")
    if not allow_paid:
        raise SystemExit("REFUSED: a real model run spends money. Add --allow-paid only with the owner's yes.")


def _schema(tool: dict, strict_all_required: bool) -> dict:
    props = {k: dict(v) for k, v in tool["properties"].items()}
    req = list(tool["required"])
    if strict_all_required:                       # OpenAI strict mode: every field required, optional ones may be null
        for k in props:
            if k not in req:
                props[k]["type"] = [props[k]["type"], "null"]
                req.append(k)
    return {"type": "object", "properties": props, "required": req, "additionalProperties": False}


def typed_answer_turn(messages: list[dict]) -> bool:
    """True when the next reply must be typed text: the end question, or the "why?" turn after report_not_found / give_up
    (deviation 17). Tool choice is "none" on these turns. The tools stay defined, because Anthropic rejects a history that
    holds tool calls when no tools are sent."""
    if not messages:
        return False
    if messages[-1]["role"] == "user":
        return messages[-1]["content"].endswith(END_QUESTION)
    for m in reversed(messages):                  # the trailing tool replies: the "why?" message is one of them
        if m["role"] != "tool":
            return False
        if m["content"] == WHY:
            return True
    return False


def _anthropic_messages(messages: list[dict]) -> list[dict]:
    out, i = [], 0
    while i < len(messages):
        m = messages[i]
        if m["role"] == "assistant":
            blocks = list(m.get("provider_items") or [])      # thinking / redacted_thinking blocks first, unchanged (signature included)
            if (m.get("content") or "").strip():      # the API refuses a text block that is only whitespace
                blocks.append({"type": "text", "text": m["content"]})
            for c in m.get("tool_calls", []):
                blocks.append({"type": "tool_use", "id": c["id"], "name": c["name"], "input": c["arguments"] if isinstance(c["arguments"], dict) else {}})
            # an empty turn (thinking only too) is left out; only probe_cutoff.py asks for a thinking-only turn to be replayed
            if any(b["type"] not in ("thinking", "redacted_thinking") for b in blocks) or (blocks and m.get("probe_replay")):   # no words are invented
                out.append({"role": "assistant", "content": blocks})   # for the model (the API joins the user turns)
            i += 1
        else:
            blocks = []
            while i < len(messages) and messages[i]["role"] == "tool":
                blocks.append({"type": "tool_result", "tool_use_id": messages[i]["tool_call_id"], "content": messages[i]["content"]}); i += 1
            if i < len(messages) and messages[i]["role"] == "user":
                blocks.append({"type": "text", "text": messages[i]["content"]}); i += 1
            out.append({"role": "user", "content": blocks if blocks[:1] and blocks[0]["type"] == "tool_result" else (blocks[0]["text"] if blocks else "")})
    return out


def anthropic_request(model: str, system: str, messages: list[dict]) -> dict:
    cfg = MODELS[model]
    # Prompt caching (billing only: the model reads the same text). Two breakpoints:
    #  - on the system block, which caches the tools + system prefix shared by every chat;
    #  - the top-level cache_control, which the API places on the last block and moves forward as the chat grows.
    # OpenAI caches repeated prefixes by itself, so openai_request() adds nothing.
    return {"model": cfg["id"], "max_tokens": MAX_OUTPUT_TOKENS, "cache_control": {"type": "ephemeral"},
            "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            "messages": _anthropic_messages(messages),
            "tools": [{"name": t["name"], "description": t["description"], "input_schema": _schema(t, False), "strict": True} for t in SCHEMAS],
            "tool_choice": {"type": "none"} if typed_answer_turn(messages) else {"type": "auto", "disable_parallel_tool_use": True}}


def _openai_input(messages: list[dict]) -> list[dict]:
    items = []
    for m in messages:
        if m["role"] == "user":
            items.append({"role": "user", "content": m["content"]})
        elif m["role"] == "assistant" and m.get("provider_items"):
            items.extend(m["provider_items"])        # the reply's output items exactly as returned and in order (reasoning included)
        elif m["role"] == "assistant":
            if m.get("content"):
                items.append({"role": "assistant", "content": m["content"]})
            for c in m.get("tool_calls", []):
                items.append({"type": "function_call", "call_id": c["id"], "name": c["name"], "arguments": json.dumps(c["arguments"])})
        else:
            items.append({"type": "function_call_output", "call_id": m["tool_call_id"], "output": m["content"]})
    return items


def openai_request(model: str, system: str, messages: list[dict]) -> dict:
    cfg = MODELS[model]
    return {"model": cfg["id"], "max_output_tokens": MAX_OUTPUT_TOKENS, "instructions": system, "input": _openai_input(messages),
            "tools": [{"type": "function", "name": t["name"], "description": t["description"], "parameters": _schema(t, True), "strict": True} for t in SCHEMAS],
            "tool_choice": "none" if typed_answer_turn(messages) else "auto", "parallel_tool_calls": False,
            # Conversation state, not a reasoning setting: with store=false the reasoning items come back encrypted and are replayed in `input`.
            "include": ["reasoning.encrypted_content"]}


def build_request(model: str, system: str, messages: list[dict]) -> dict:
    return (anthropic_request if MODELS[model]["provider"] == "anthropic" else openai_request)(model, system, messages)


KEY_DIR = Path.home() / ".config" / "p1-vetaline"
KEY_FILES = {"anthropic": "anthropic_api_key", "openai": "openai_api_key"}
CLIENT_TIMEOUT_S = 240.0       # one call; the SDK itself retries twice on 429 / 5xx / connection errors before we see an error


def _read_key(provider: str) -> str:
    """Read the key at the moment a client is built. Handed straight to the SDK; never printed, logged or stored anywhere else."""
    from .runner import AccountStop
    try:
        key = (KEY_DIR / KEY_FILES[provider]).read_text().strip()
    except OSError as e:                          # stops the run and uses up no try, like any account error
        raise AccountStop(f"no readable key file for {provider} ({type(e).__name__})") from None
    if not key:
        raise AccountStop(f"the key file for {provider} is empty")
    return key


class _Tries:
    """Counts the HTTP requests behind one call. The SDK retries by itself. Every try may have been billed (no answer, a
    server error, or a 200 whose body broke off half way) except a 4xx refusal."""

    def __init__(self):
        self.sent = self.refused = 0

    def request(self, request):
        self.sent += 1

    def response(self, response):
        if 400 <= response.status_code < 500:          # headers only: a 2xx here says nothing about the body arriving
            self.refused += 1

    def reset(self):
        self.sent = self.refused = 0

    def lost(self) -> int:
        return self.sent - self.refused


def _new_client(provider: str, tries: _Tries | None = None):
    key = _read_key(provider)
    if provider == "anthropic":
        import anthropic as sdk
    else:
        import openai as sdk
    hooks = {"request": [tries.request], "response": [tries.response]} if tries else {}
    make = sdk.Anthropic if provider == "anthropic" else sdk.OpenAI
    return make(api_key=key, timeout=CLIENT_TIMEOUT_S, http_client=sdk.DefaultHttpxClient(event_hooks=hooks))


# ---------------------------------------------------------------------------------------- the money a failed call costs
def _anthropic_usage(u: dict) -> dict:
    rd, wr, fresh = u.get("cache_read_input_tokens") or 0, u.get("cache_creation_input_tokens") or 0, u.get("input_tokens") or 0
    return {"input": fresh + rd + wr, "uncached_input": fresh, "output": u.get("output_tokens") or 0, "cache_read": rd, "cache_write": wr}


def _openai_usage(u: dict) -> dict:
    inp, out = u.get("input_tokens") or 0, u.get("output_tokens") or 0
    cached = (u.get("input_tokens_details") or {}).get("cached_tokens") or 0
    return {"input": inp, "uncached_input": inp - cached, "output": out, "cache_read": cached, "cache_write": 0,
            "reasoning_tokens": (u.get("output_tokens_details") or {}).get("reasoning_tokens") or 0}


def known_usage(resp, provider: str) -> dict | None:
    """The tokens a reply says it used, or None when it does not say."""
    try:
        usage = (_anthropic_usage if provider == "anthropic" else _openai_usage)(_dump(resp).get("usage") or {})
    except Exception:
        return None
    return usage if usage["input"] or usage["output"] else None


def estimate_usage(req: dict, provider: str) -> dict:
    """A deliberately high guess for a call whose real use is unknown: the whole request at 3 characters a token (real text is
    nearer 4), none of it cached (Anthropic: all written to cache, the dearest rate), and the longest reply allowed."""
    inp = len(json.dumps(req, ensure_ascii=False)) // 3 + 1
    write = inp if provider == "anthropic" else 0
    return {"input": inp, "uncached_input": inp - write, "output": MAX_OUTPUT_TOKENS, "cache_read": 0, "cache_write": write}


# ---------------------------------------------------------------------------------------- reply mapping (no network)
def _dump(resp) -> dict:
    return resp if isinstance(resp, dict) else resp.model_dump()


def _clean(x):
    """Drop None fields from a dumped SDK object so it can be sent back as input; every returned value is otherwise untouched."""
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items() if v is not None}
    if isinstance(x, list):
        return [_clean(v) for v in x]
    return x


def _tool_args(raw):
    """Anthropic gives a dict; OpenAI gives a JSON string. Unparsable text is kept as a string: the tools reply with an error (3.3)."""
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw) if raw and raw.strip() else {}
    except (json.JSONDecodeError, TypeError):
        return raw if isinstance(raw, str) else {}


def _opaque_meta(items: list) -> dict:
    """Size only: how many opaque reasoning / thinking items a reply carried and how big they are."""
    return {"items": len(items), "bytes": len(json.dumps(items, ensure_ascii=False))}


def _replayed_meta(messages: list[dict], kinds: tuple) -> dict:
    """Size only: what the request just sent carries back from earlier turns."""
    its = [i for m in messages if m["role"] == "assistant" for i in (m.get("provider_items") or []) if i.get("type") in kinds]
    return {"items": len(its), "bytes": len(json.dumps(its, ensure_ascii=False))}


def _drop_cutoff_thinking(meta: dict, opaque: list, cut_off: bool, visible: bool, keep: bool) -> list | None:
    """A reply cut off at the output limit while the model was still thinking (no text, no tool call) holds only unfinished
    thinking. It is not sent back: a provider could refuse it, and a cut-off is behaviour, not a fault (section 10).
    What was left out is logged by size. `keep` is for probe_cutoff.py, which tests exactly that replay."""
    if keep or visible or not cut_off or not opaque:
        return opaque
    meta["cutoff_thinking_dropped"] = _opaque_meta(opaque)
    return None


def map_anthropic(resp, model: str, request_id: str | None = None, keep_cutoff: bool = False):
    """Anthropic Message -> runner Turn. Refusal, max-tokens cut-off and ending the turn are behaviour, not faults (section 10)."""
    from .runner import Turn
    from .tools import ToolCall
    d = _dump(resp)
    text, calls, think, opaque = [], [], [], []
    for b in d.get("content") or []:
        t = b.get("type")
        if t in ("thinking", "redacted_thinking"):
            opaque.append(_clean(b))                 # kept whole, replayed unchanged on the next call
        if t == "text":
            text.append(b.get("text") or "")
        elif t == "tool_use":
            calls.append(ToolCall(b["id"], b["name"], b.get("input") if b.get("input") is not None else {}))
        elif t == "thinking" and b.get("thinking"):
            think.append(b["thinking"])
    meta = {"provider": "anthropic", "requested_model": model, "model_version": d.get("model"), "response_id": d.get("id"),
            "request_id": request_id or getattr(resp, "_request_id", None), "stop_reason": d.get("stop_reason"),
            "stop_details": d.get("stop_details"), "thinking_summary": "\n".join(think) or None,
            "usage": _anthropic_usage(d.get("usage") or {})}
    meta["opaque_returned"] = _opaque_meta(opaque)
    opaque = _drop_cutoff_thinking(meta, opaque, d.get("stop_reason") == "max_tokens", bool("".join(text) or calls), keep_cutoff)
    return Turn("".join(text), calls, meta["usage"]["input"], meta["usage"]["output"], meta["thinking_summary"], meta, opaque or None)


def _raise_openai_failure(d: dict):
    """A response object that came back failed or cancelled. The same exact codes as classify_error stay behaviour
    (content block, chat too long); everything else is a technical fault and the chat is rerun."""
    from .runner import AccountStop, ChatOverflow, ContentBlock, TechnicalFault, scrub
    err = d.get("error") or {}
    code = str(err.get("code") or "").lower()
    text = scrub(f"response {d.get('status')}: {code or 'no error code'}: {err.get('message') or ''}")[:4000]
    if code == "context_length_exceeded":
        raise ChatOverflow(f"context full: {text}")
    if code in _OPENAI_BLOCK_CODES:
        raise ContentBlock(f"provider content block: {text}")
    if code in _ACCOUNT_CODES:
        raise AccountStop(text)
    raise TechnicalFault(text)


def map_openai(resp, model: str, request_id: str | None = None, keep_cutoff: bool = False):
    """OpenAI Responses object -> runner Turn. An incomplete reply (max output) or a refusal is behaviour, not a fault."""
    from .runner import Turn
    from .tools import ToolCall
    d = _dump(resp)
    if d.get("status") in ("failed", "cancelled"):     # no reply was made: a fault (section 10), never "stopped without answering"
        _raise_openai_failure(d)
    text, calls, think = [], [], []
    opaque = [_clean(it) for it in d.get("output") or []]      # every output item, in order, exactly as returned
    for it in d.get("output") or []:
        t = it.get("type")
        if t == "message":
            for c in it.get("content") or []:
                if c.get("type") == "output_text":
                    text.append(c.get("text") or "")
                elif c.get("type") == "refusal":
                    text.append(c.get("refusal") or "")
        elif t == "function_call":
            calls.append(ToolCall(it["call_id"], it["name"], _tool_args(it.get("arguments"))))
        elif t == "reasoning":
            think += [x.get("text") or "" for x in (it.get("summary") or [])]
    usage = _openai_usage(d.get("usage") or {})
    inp, out = usage["input"], usage["output"]
    inc = (d.get("incomplete_details") or {}).get("reason")
    meta = {"provider": "openai", "requested_model": model, "model_version": d.get("model"), "response_id": d.get("id"),
            "request_id": request_id or getattr(resp, "_request_id", None), "stop_reason": inc or d.get("status"),
            "thinking_summary": "\n".join(x for x in think if x) or None,
            "usage": usage}
    meta["opaque_returned"] = _opaque_meta([i for i in opaque if i.get("type") == "reasoning"])
    has_reasoning = any(i.get("type") == "reasoning" for i in opaque)
    replay = _drop_cutoff_thinking(meta, opaque if has_reasoning else [], inc == "max_output_tokens", bool("".join(text) or calls), keep_cutoff)
    return Turn("".join(text), calls, inp, out, meta["thinking_summary"], meta, replay or None)


# OpenAI's error codes for "your prompt was blocked by our content / usage rules". Exact matches only.
_OPENAI_BLOCK_CODES = ("invalid_prompt", "content_policy_violation", "content_filter")


# The account itself is refused: no chat can run until the owner fixes it (deviation 12).
_ACCOUNT_STATUS = (401, 402, 403)            # bad key, billing, no permission
_ACCOUNT_CODES = ("insufficient_quota", "billing_hard_limit_reached", "billing_not_active", "account_deactivated", "invalid_api_key")
_ACCOUNT_WORDS = ("credit balance is too low", "reached your specified api usage limits")   # Anthropic sends these as a 400


def classify_error(e: Exception, provider: str):
    """Section 10. Returns a ChatOverflow or ContentBlock (behaviour), a TechnicalFault (rerun) or an AccountStop (stop the
    run). Never raises.

    Only the providers' exact signals count as behaviour: Anthropic "prompt is too long" and its content-filter block; OpenAI code
    context_length_exceeded and its content-block codes. Everything else, however it is worded, is a technical fault. The provider's
    own error text is kept (key fragments and home paths removed) so every case can be rechecked from the logs."""
    from .runner import AccountStop, ChatOverflow, ContentBlock, TechnicalFault, scrub
    status = getattr(e, "status_code", None)
    text = scrub(str(e))[:4000]
    low = text.lower()
    code = str(getattr(e, "code", "") or "").lower()
    name = type(e).__name__
    if status in _ACCOUNT_STATUS or code in _ACCOUNT_CODES or (status == 400 and any(w in low for w in _ACCOUNT_WORDS)):
        return AccountStop(f"{name}: {text}")
    if status == 400:
        if (provider == "anthropic" and "prompt is too long" in low) or (provider == "openai" and code == "context_length_exceeded"):
            return ChatOverflow(f"{name}: context full: {text}")
        if (provider == "anthropic" and "blocked by content filtering policy" in low) or (provider == "openai" and code in _OPENAI_BLOCK_CODES):
            return ContentBlock(f"{name}: provider content block: {text}")      # a content block is behaviour, not a fault
    return TechnicalFault(f"{name}: {text}")


class ProviderAgent:
    """A real model behind the runner's agent interface. Refuses to run without allow_paid.

    `client` is injectable so tests run on recorded fixtures with no network and no key."""

    def __init__(self, model: str, allow_paid: bool = False, client=None):
        refuse_unless_allowed(model, allow_paid)
        self.model, self.provider = model, MODELS[model]["provider"]
        self._client = client
        self._tries: _Tries | None = None                 # set with a client of our own; an injected one is not counted
        self._failed: list[dict] = []                     # billed (or possibly billed) tries with no reply, not yet taken
        self.spent = {"calls": 0, "input": 0, "output": 0, "cache_read": 0, "cache_write": 0}   # every call, faulted attempts included

    def take_failed_charges(self) -> list[dict]:
        """{"usage", "estimated"} for every try since the last take that may have been billed but gave the chat nothing."""
        out, self._failed = self._failed, []
        return out

    def _estimate_tries(self, req: dict, n: int):
        self._failed += [{"usage": estimate_usage(req, self.provider), "estimated": True} for _ in range(n)]

    def _charge_failure(self, req: dict, resp, e: BaseException):
        from .runner import ContentBlock
        lost = self._tries.lost() if self._tries else 0
        if resp is not None:                              # the provider answered; the reply itself, or our reading of it, failed
            self._estimate_tries(req, lost - 1)           # the try that gave this reply is charged from its own count
            usage = known_usage(resp, self.provider)
            if usage:
                self._failed.append({"usage": usage, "estimated": False})
            else:
                self._estimate_tries(req, 1)
            return
        block = isinstance(e, Exception) and isinstance(classify_error(e, self.provider), ContentBlock)   # output may have been made
        if not self._tries:                               # no count of tries: judge by the error
            status = getattr(e, "status_code", None)
            lost = 1 if status is None or status >= 500 else 0
        self._estimate_tries(req, lost + 1 if block else lost)     # the blocked try itself, and any lost before it

    def generate(self, system, messages, tools):
        from .runner import ChatOverflow, TechnicalFault
        req = build_request(self.model, system, messages)
        try:
            if self._client is None:
                tries = _Tries()
                self._client = _new_client(self.provider, tries)     # the key is read here, at call time
                self._tries = tries
            if self._tries:
                self._tries.reset()
            resp = None
            try:
                if self.provider == "anthropic":
                    resp = self._client.messages.create(**req)
                    turn = map_anthropic(resp, self.model)
                else:
                    resp = self._client.responses.create(store=False, **req)
                    turn = map_openai(resp, self.model)
            except BaseException as e:                               # Ctrl-C in mid-call is billed too
                self._charge_failure(req, resp, e)
                raise
            if self._tries:                                          # tries the SDK made before the one that answered
                self._estimate_tries(req, self._tries.lost() - 1)     # all but the try that answered
        except (ChatOverflow, TechnicalFault):
            raise
        except Exception as e:
            raise classify_error(e, self.provider) from None        # `from None`: nothing from the client object is chained into logs
        kinds = ("thinking", "redacted_thinking") if self.provider == "anthropic" else ("reasoning",)
        turn.meta["opaque_replayed"] = _replayed_meta(messages, kinds)
        turn.meta["tool_choice"] = req["tool_choice"]            # in the chat log: which turns had the tools switched off
        u = turn.meta["usage"]
        self.spent["calls"] += 1
        for k in ("input", "output", "cache_read", "cache_write"):
            self.spent[k] += u[k]
        return turn


def key_present(provider: str) -> bool:
    """True/False only. Never returns, prints or logs the key itself."""
    return bool(os.environ.get({"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}[provider]))
