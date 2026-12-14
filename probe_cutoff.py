#!/usr/bin/env python3
"""A paid probe for one open question of the code review. NOT RUN YET: it spends money (well under one cent).

    python probe_cutoff.py --allow-paid             # ONE tiny call per provider, max output 16 tokens
    python probe_cutoff.py --allow-paid --replay    # also sends a cut-off reply back once (one more call per provider)

The question: a reply cut off at the length limit while the model is still thinking is replayed on the next call. Can the
provider reject that? If it did, the chat would count as a technical fault although section 10 says a cut-off is behaviour.
The first call shows what a cut-off reply holds. Only --replay shows whether sending it back is accepted.
Since 12 Dec the run itself does not send such a reply back (vt/models.py), so this only checks whether that guard was needed.
"ACCEPTED" is printed only when a reply that was cut off while thinking really was sent back and taken.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vt import models  # noqa: E402
from vt import text as T  # noqa: E402
from vt.schedule import load_sets  # noqa: E402

PROBE_MODELS = {"anthropic": "claude-haiku-5-5", "openai": "gpt-6-luna"}     # the small, cheap one of each
TINY_MAX_OUTPUT = 16


def _call(client, provider: str, model: str, system: str, messages: list):
    """The same request and reply mapping as the real run; only the maximum output is made tiny."""
    req = models.build_request(model, system, messages)
    if provider == "anthropic":
        return models.map_anthropic(client.messages.create(**{**req, "max_tokens": TINY_MAX_OUTPUT}), model, keep_cutoff=True)
    return models.map_openai(client.responses.create(store=False, **{**req, "max_output_tokens": TINY_MAX_OUTPUT}), model, keep_cutoff=True)


def _describe(turn) -> str:
    items = [i.get("type") for i in turn.provider_items or []]
    return (f"stop_reason={turn.meta['stop_reason']} visible_text={bool(turn.text)} tool_calls={len(turn.tool_calls)} "
            f"items_that_would_be_replayed={items} output_tokens={turn.output_tokens}")


def probe(provider: str, client, replay: bool = False, say=print):
    model = PROBE_MODELS[provider]
    sets = load_sets()
    system = T.system_prompt(False)
    messages = [{"role": "user", "content": T.new_request(sets[0]["tests"][0]["question"])}]
    try:
        turn = _call(client, provider, model, system, messages)
    except Exception as e:
        out = models.classify_error(e, provider)
        say(f"{provider} {model} call 1 ERROR -> {type(out).__name__}: {out}")
        return
    say(f"{provider} {model} call 1: {_describe(turn)}")
    if not replay:
        return
    kinds = ("thinking", "redacted_thinking", "reasoning")
    cut = turn.meta["stop_reason"] in ("max_tokens", "max_output_tokens")
    if not cut or turn.text or turn.tool_calls or not any(i.get("type") in kinds for i in turn.provider_items or []):
        say(f"{provider}: nothing to replay (no reply cut off while thinking came back), so this run does not settle the question.")
        return
    # exactly what the runner does next: the cut-off reply stays in the chat, then the board line and the next request
    messages += [{"role": "assistant", "content": turn.text, "tool_calls": [], "provider_items": turn.provider_items, "probe_replay": True},
                 {"role": "user", "content": T.board_line(1, False, None) + "\n" + T.new_request(sets[0]["tests"][1]["question"])}]
    try:
        say(f"{provider} {model} call 2 (replay ACCEPTED): {_describe(_call(client, provider, model, system, messages))}")
    except Exception as e:
        out = models.classify_error(e, provider)
        say(f"{provider} {model} call 2 (replay REJECTED) -> {type(out).__name__}: {out}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--allow-paid", action="store_true", help="REQUIRED: these are real calls")
    ap.add_argument("--replay", action="store_true", help="second call per provider that sends the cut-off reply back")
    a = ap.parse_args(argv)
    for model in PROBE_MODELS.values():
        models.refuse_unless_allowed(model, a.allow_paid)
    for provider in PROBE_MODELS:
        probe(provider, models._new_client(provider), a.replay)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
