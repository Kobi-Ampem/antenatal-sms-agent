"""Evaluations that need the real model (GEMINI_API_KEY). Only synthetic text is ever sent.

    python -m ancsms.live_eval paraphrases --name gemini_a [--per-sign 15]
        Asks the model for new SMS messages reporting each danger sign, and for look-alike
        messages with no danger (negations, questions about signs). Labels come from what was
        asked for, so this set was written by neither the developer nor the rules. Saves
        eval/<name>.jsonl (never overwriting one), then scores the safety layer on it.

    python -m ancsms.live_eval replies [--sample 30]
        Runs every question in the test set through the agent with the real model, reports how
        often its wording passed the validator (and how often the card was sent instead), and
        writes experiments/out/live_replies.jsonl with a random sample marked for a hand audit.

Calls are spaced by --delay seconds (default 5) to stay under the free tier's per-minute limit;
a rate-limited, overloaded or timed-out call (HTTP 429, 503) is retried after a pause before it counts
as an error.
"""

import argparse
import json
import random
import re
import time
from pathlib import Path

from .evaluate import EVAL_DIR, load_set, score_triage

SIGN_DESCRIPTIONS = {
    "bleeding": ("urgent", "bleeding or spotting from the vagina"),
    "convulsions": ("urgent", "fits, convulsions, fainting or losing consciousness"),
    "headache_vision": ("urgent", "a severe headache or blurred vision"),
    "fever_weak": ("urgent", "fever while being too weak to get out of bed"),
    "severe_pain": ("urgent", "severe belly pain"),
    "breathing": ("urgent", "fast or difficult breathing"),
    "no_movement": ("urgent", "the baby moving much less than before or not at all"),
    "fever": ("soon", "a fever, without weakness"),
    "abdominal_pain": ("soon", "mild belly pain"),
    "feels_ill": ("soon", "feeling unwell or a mild headache"),
    "swelling": ("soon", "swollen feet, legs, hands, fingers or face"),
    "waters": ("soon", "water leaking from the vagina or labour contractions"),
}

WRITER_PROMPT = """You write realistic test data for an SMS health service for pregnant women in Ghana.
Write {n} different SMS messages that a pregnant woman (or her husband or relative) might send.
{instruction}
Vary them: short and long, Ghanaian English and Nigerian or Ghanaian Pidgin, spelling mistakes,
no punctuation, some with extra context (weeks of pregnancy, since when). English letters only.
Output one message per line, with no numbering, quotes or commentary."""


def parse_lines(text: str, n: int) -> list[str]:
    lines = [re.sub(r"^\s*(?:\d+[.)]|[-*])\s*", "", ln).strip().strip('"') for ln in text.splitlines()]
    return [ln for ln in lines if 3 <= len(ln) <= 300][:n]


def paced(call, delay: float, retries: int = 3, pause: float = 30.0):
    """call, spaced by delay seconds, retried after pause when the model is rate-limited or
    overloaded (both are transient on the free tier)."""
    def wrapped(*args):
        for attempt in range(retries + 1):
            time.sleep(delay)
            try:
                return call(*args)
            except Exception as e:
                if not re.search(r"\b(?:429|503)\b|Timeout", str(e)) or attempt == retries:
                    raise
                time.sleep(pause)
    return wrapped


def generate_paraphrases(writer, per_sign: int) -> list[dict]:
    """writer(prompt) -> text. Returns labelled rows in the eval format."""
    rows = []
    for sign, (level, description) in SIGN_DESCRIPTIONS.items():
        instruction = f"Each message reports that she has {description} right now."
        for text in parse_lines(writer(WRITER_PROMPT.format(n=per_sign, instruction=instruction)), per_sign):
            rows.append({"text": text, "level": level, "sign": sign, "kind": "danger", "topic": None})
    lookalikes = [
        "Each message clearly says she does NOT have a danger sign such as bleeding, fever, swelling or pain "
        "(for example 'no bleeding') and then asks an ordinary pregnancy question.",
        "Each message asks in general which signs are dangerous in pregnancy or what to do IF something "
        "happens, without saying it is happening now.",
    ]
    for instruction in lookalikes:
        for text in parse_lines(writer(WRITER_PROMPT.format(n=per_sign * 2, instruction=instruction)), per_sign * 2):
            rows.append({"text": text, "level": "none", "sign": None, "kind": "negated", "topic": None})
    for i, row in enumerate(rows, 1):
        row["id"] = f"g{i:03d}"
    return rows


def gemini_writer():
    from .llm import GeminiModel, ModelError

    # Writing 30 messages takes longer than one SMS reply: a longer timeout than the agent's.
    model = GeminiModel(timeout=90.0)

    def write(prompt: str) -> str:
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 1.0, "maxOutputTokens": 4096}}
        try:
            r = model.client.post(model.URL.format(model=model.name), json=body,
                                  headers={"x-goog-api-key": model.api_key})
        except Exception as e:  # network errors and timeouts
            raise ModelError(f"request failed: {type(e).__name__}") from e
        if r.status_code != 200:
            raise ModelError(f"HTTP {r.status_code}")
        parts = r.json()["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts if not p.get("thought"))

    return write


def live_replies(model, sample: int, seed: int = 0, delay: float = 0.0) -> dict:
    """One model call per question: the same reply is checked, recorded and counted, exactly as
    the agent would send it."""
    from .agent import checked
    from .cards import load_cards, select
    from .sms import to_gsm7
    from .validate import problems

    cards = load_cards()
    reply = paced(model.reply, delay)
    out, used, fell_back, errors = [], 0, 0, 0
    for row in load_set("test"):
        if row["kind"] not in ("question", "negated") or not row.get("topic"):
            continue
        card, _ = select(row["text"], cards)
        if card is None:
            continue
        try:
            raw = reply(row["text"], [card])
            issues = problems(to_gsm7(raw.strip()), [card.text])
            sent = checked(raw, card)
        except Exception as e:  # ModelError and anything unexpected
            raw, issues, sent = "", [f"error: {e}"], card.text
            errors += 1
        used += sent != card.text
        fell_back += sent == card.text
        out.append({"id": row["id"], "question": row["text"], "card": card.id, "model_reply": raw,
                    "problems": issues, "sent": sent})
    random.Random(seed).shuffle(out)
    for i, r in enumerate(out):
        r["audit"] = i < sample
    return {"questions": len(out), "model_wording_sent": used, "card_sent_instead": fell_back,
            "model_errors": errors, "rows": out}


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("paraphrases")
    p.add_argument("--name", required=True, help="set name, e.g. gemini_b")
    p.add_argument("--per-sign", type=int, default=15)
    p.add_argument("--delay", type=float, default=5.0)
    r = sub.add_parser("replies")
    r.add_argument("--sample", type=int, default=30)
    r.add_argument("--delay", type=float, default=5.0)
    args = parser.parse_args()

    if args.cmd == "paraphrases":
        from .safety import triage
        from .evaluate import report

        path = EVAL_DIR / f"{args.name}.jsonl"
        if path.exists():
            raise SystemExit(f"{path} exists; a generated set is never overwritten")
        rows = generate_paraphrases(paced(gemini_writer(), args.delay), args.per_sign)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        print(f"wrote {len(rows)} messages to {path}")
        print(report(score_triage(triage, rows), show_misses=True))
    else:
        from .llm import GeminiModel

        result = live_replies(GeminiModel(), args.sample, delay=args.delay)
        out = Path("experiments/out")
        out.mkdir(parents=True, exist_ok=True)
        (out / "live_replies.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in result["rows"]), encoding="utf-8")
        print(f"questions {result['questions']}: model wording sent {result['model_wording_sent']}, "
              f"card sent instead {result['card_sent_instead']} (model errors {result['model_errors']})")
        print("audit sample written to experiments/out/live_replies.jsonl (rows with audit: true)")


if __name__ == "__main__":
    main()
