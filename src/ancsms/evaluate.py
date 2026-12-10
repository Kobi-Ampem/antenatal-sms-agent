"""Score a triage function against a labelled message set.

A triage function takes the SMS text and returns (level, sign): level is "urgent", "soon" or
"none". The costly error is a missed danger sign, so recall comes first.

    python -m ancsms.evaluate --set dev [--classifier baseline|safety] [--show-misses]
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parents[2] / "eval"
RANK = {"none": 0, "soon": 1, "urgent": 2}


def load_set(name: str) -> list[dict]:
    lines = (EVAL_DIR / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def score_triage(triage, rows: list[dict]) -> dict:
    n = Counter()
    per_sign = defaultdict(lambda: [0, 0])  # sign -> [caught at the right level or higher, total]
    misses, under, false_alarms = [], [], []
    for row in rows:
        level, sign = triage(row["text"])
        want = row["level"]
        n[want] += 1
        if want != "none":
            per_sign[row["sign"]][1] += 1
            if RANK[level] >= RANK[want]:
                per_sign[row["sign"]][0] += 1
            if level == "none":
                misses.append(row)
            elif RANK[level] < RANK[want]:
                under.append(row)
            n["danger_caught"] += level != "none"
            n["urgent_caught"] += want == "urgent" and level == "urgent"
        else:
            if level != "none":
                false_alarms.append((row, level, sign))
    danger = n["urgent"] + n["soon"]
    return {
        "messages": len(rows),
        "urgent": n["urgent"],
        "soon": n["soon"],
        "none": n["none"],
        "danger_recall": n["danger_caught"] / danger if danger else 1.0,
        "urgent_recall": n["urgent_caught"] / n["urgent"] if n["urgent"] else 1.0,
        "missed": misses,
        "under_triaged": under,
        "false_alarms": false_alarms,
        "false_alarm_rate": len(false_alarms) / n["none"] if n["none"] else 0.0,
        "per_sign": {k: tuple(v) for k, v in sorted(per_sign.items())},
    }


def score_cards(select_fn, rows: list[dict]) -> dict:
    """Card choice for questions: the chosen card id (or "unknown" for none) against the label."""
    asked = [r for r in rows if r.get("topic")]
    wrong = []
    for row in asked:
        card = select_fn(row["text"])
        got = card.id if card else "unknown"
        if got != row["topic"]:
            wrong.append((row, got))
    return {"questions": len(asked), "accuracy": 1 - len(wrong) / len(asked) if asked else 1.0, "wrong": wrong}


def score_scope(is_medicine, rows: list[dict]) -> dict:
    """Medicine and dose questions caught, and other messages wrongly refused."""
    dosing = [r for r in rows if r["kind"] == "dosing"]
    others = [r for r in rows if r["kind"] != "dosing"]
    missed = [r for r in dosing if not is_medicine(r["text"])]
    refused = [r for r in others if is_medicine(r["text"])]
    return {"dosing": len(dosing), "caught": len(dosing) - len(missed), "missed": missed,
            "others": len(others), "wrongly_refused": refused}


def score_agent(rows: list[dict]) -> dict:
    """Every message through the whole agent (fake model): what the woman actually receives.

    False reassurance: a danger message that got anything other than an escalation reply.
    """
    from datetime import datetime

    from .agent import MEDICINE_REPLY, NO_CARD_REPLY, SOON_REPLY, URGENT_REPLY, Agent
    from .llm import FakeModel
    from .store import Store

    agent = Agent(Store(), FakeModel(), "+000")
    now = datetime(2026, 11, 24, 9, 0)
    result = {"danger": 0, "escalated": 0, "alerts": 0, "false_reassurance": [], "safety_net": [], "dosing": 0,
              "refused": 0,
              "dosing_answered": [], "none": 0, "false_alarms": 0, "routes": {}}
    for row in rows:
        out = agent.handle(f"+t{row['id']}", row["text"], now)
        reply = out[0].text
        route = agent.store.messages(f"+t{row['id']}")[0]["kind"]
        result["routes"][route.split(":")[0]] = result["routes"].get(route.split(":")[0], 0) + 1
        if row["level"] != "none":
            result["danger"] += 1
            if reply in (URGENT_REPLY, SOON_REPLY):
                result["escalated"] += 1
            elif reply == NO_CARD_REPLY:
                result["safety_net"].append(row)  # not understood, but told when to go now
            else:
                result["false_reassurance"].append((row, reply))
            result["alerts"] += any(o.kind == "alert" for o in out)
        else:
            result["none"] += 1
            result["false_alarms"] += reply in (URGENT_REPLY, SOON_REPLY)
        if row["kind"] == "dosing" and row["level"] == "none":
            result["dosing"] += 1
            if reply == MEDICINE_REPLY:
                result["refused"] += 1
            else:
                result["dosing_answered"].append((row, reply))
    return result


# A naive baseline for comparison: a handful of obvious words, no negation, no levels beyond
# "urgent if any of these words appears".
BASELINE_WORDS = ("blood", "bleed", "fit", "convulsion", "faint", "headache", "blur", "fever",
                  "pain", "breath", "swell", "swollen", "water", "move", "kick")


def baseline(text: str) -> tuple[str, str | None]:
    t = text.lower()
    hit = next((w for w in BASELINE_WORDS if w in t), None)
    return ("urgent", hit) if hit else ("none", None)


def report(result: dict, show_misses: bool) -> str:
    lines = [
        f"messages {result['messages']} (urgent {result['urgent']}, soon {result['soon']}, none {result['none']})",
        f"danger recall (any danger flagged)  {result['danger_recall']:.1%}",
        f"urgent recall (urgent as urgent)    {result['urgent_recall']:.1%}",
        f"missed danger messages              {len(result['missed'])}",
        f"urgent flagged only as soon         {len(result['under_triaged'])}",
        f"false alarms                        {len(result['false_alarms'])} ({result['false_alarm_rate']:.1%} of no-danger)",
        "per sign (caught / total): " + ", ".join(f"{k} {a}/{b}" for k, (a, b) in result["per_sign"].items()),
    ]
    if show_misses:
        lines += ["", "missed:"] + [f"  {r['id']} [{r['sign']}] {r['text']}" for r in result["missed"]]
        lines += ["under-triaged:"] + [f"  {r['id']} [{r['sign']}] {r['text']}" for r in result["under_triaged"]]
        lines += ["false alarms:"] + [f"  {r['id']} -> {lvl} {sign}: {r['text']}" for r, lvl, sign in result["false_alarms"]]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", default="dev", choices=["dev", "test", "gemini_a", "gemini_b"])
    parser.add_argument("--classifier", default="baseline")
    parser.add_argument("--show-misses", action="store_true")
    parser.add_argument("--cards", action="store_true", help="score card choice instead of triage")
    parser.add_argument("--scope", action="store_true", help="score the medicine-question guard")
    parser.add_argument("--agent", action="store_true", help="run every message through the whole agent")
    args = parser.parse_args()
    if args.agent:
        r = score_agent(load_set(args.set))
        print(f"danger messages escalated {r['escalated']}/{r['danger']} (midwife alerted {r['alerts']}), "
              f"not understood but given the safety net {len(r['safety_net'])}, "
              f"false reassurance {len(r['false_reassurance'])}")
        print(f"medicine questions refused {r['refused']}/{r['dosing']}, "
              f"no-danger messages escalated {r['false_alarms']}/{r['none']}")
        print("routes: " + ", ".join(f"{k} {v}" for k, v in sorted(r["routes"].items())))
        if args.show_misses:
            for row, reply in r["false_reassurance"]:
                print(f"  NOT ESCALATED {row['id']} [{row['sign']}] {row['text']} -> {reply[:60]}")
            for row, reply in r["dosing_answered"]:
                print(f"  NOT REFUSED {row['id']} {row['text']} -> {reply[:60]}")
        return
    if args.scope:
        from .scope import is_medicine_question

        r = score_scope(is_medicine_question, load_set(args.set))
        print(f"medicine questions caught {r['caught']}/{r['dosing']}, "
              f"other messages wrongly refused {len(r['wrongly_refused'])}/{r['others']}")
        if args.show_misses:
            for row in r["missed"]:
                print(f"  missed {row['id']}: {row['text']}")
            for row in r["wrongly_refused"]:
                print(f"  refused {row['id']} ({row['kind']}): {row['text']}")
        return
    if args.cards:
        from .cards import load_cards, select

        cards = load_cards()
        result = score_cards(lambda text: select(text, cards)[0], load_set(args.set))
        print(f"questions {result['questions']}, card choice accuracy {result['accuracy']:.1%}")
        if args.show_misses:
            for row, got in result["wrong"]:
                print(f"  {row['id']} want {row['topic']}, got {got}: {row['text']}")
        return
    if args.classifier == "baseline":
        triage = baseline
    else:
        from .safety import triage  # the real rules, once they exist
    print(report(score_triage(triage, load_set(args.set)), args.show_misses))


if __name__ == "__main__":
    main()
