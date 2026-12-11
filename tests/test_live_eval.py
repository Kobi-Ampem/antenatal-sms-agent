from ancsms.live_eval import SIGN_DESCRIPTIONS, generate_paraphrases, live_replies, paced, parse_lines
from ancsms.llm import FakeModel


def test_parse_lines_strips_numbering_and_junk():
    text = '1. I am bleeding\n2) "baby no dey move"\n- my feet swell\n\nok\n' + "x" * 400
    # Lines under 3 characters ("ok") and over 300 are dropped as junk.
    assert parse_lines(text, 10) == ["I am bleeding", "baby no dey move", "my feet swell"]


def test_generate_paraphrases_labels_by_request():
    prompts = []

    def writer(prompt):
        prompts.append(prompt)
        return "message one\nmessage two\nmessage three"

    rows = generate_paraphrases(writer, per_sign=2)
    assert len(prompts) == len(SIGN_DESCRIPTIONS) + 2
    danger = [r for r in rows if r["kind"] == "danger"]
    assert len(danger) == 2 * len(SIGN_DESCRIPTIONS)
    assert {r["sign"] for r in danger} == set(SIGN_DESCRIPTIONS)
    assert all(r["level"] == SIGN_DESCRIPTIONS[r["sign"]][0] for r in danger)
    assert [r["id"] for r in rows][:2] == ["g001", "g002"]


def test_live_replies_counts_fallbacks():
    good = FakeModel()                                  # echoes the card: passes, but equals the card
    result = live_replies(good, sample=5)
    assert result["questions"] > 50 and result["model_errors"] == 0
    assert sum(r["audit"] for r in result["rows"]) == 5
    bad = FakeModel(scripted=["Take 2 tablets."] * 500)
    result = live_replies(bad, sample=0)
    assert result["card_sent_instead"] == result["questions"]
    assert all(r["problems"] for r in result["rows"])


def test_live_replies_records_the_reply_it_checked():
    # One call per question, so the audited reply is the one that was sent.
    model = FakeModel(scripted=["Eat beans, eggs and green leaves every day."] * 500)
    result = live_replies(model, sample=0)
    assert len(model.calls) == result["questions"]
    for r in result["rows"]:
        assert (r["sent"] == r["model_reply"]) == (not r["problems"])


def test_paced_retries_rate_limits_only():
    calls = []

    def flaky(x):
        calls.append(x)
        if len(calls) < 3:
            raise RuntimeError("HTTP 429" if len(calls) == 1 else "HTTP 503")
        return x * 2

    assert paced(flaky, 0, pause=0)(4) == 8 and len(calls) == 3

    def broken(x):
        raise RuntimeError("HTTP 500")

    try:
        paced(broken, 0, pause=0)(1)
        raise AssertionError("HTTP 500 should not be retried")
    except RuntimeError as e:
        assert "500" in str(e)
