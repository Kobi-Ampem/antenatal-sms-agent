from datetime import datetime

import pytest

from ancsms.agent import (HELP_REPLY, MEDICINE_REPLY, NO_CARD_REPLY, SOON_REPLY, URGENT_REPLY, Agent)
from ancsms.llm import FakeModel
from ancsms.sms import is_gsm7, parts
from ancsms.store import Store

NOW = datetime(2026, 11, 24, 9, 0)
WOMAN, MIDWIFE = "+233200000001", "+233200000999"


def agent(model=None):
    return Agent(Store(), model or FakeModel(), MIDWIFE)


def test_urgent_sign_escalates_without_asking_the_model():
    model = FakeModel()
    a = agent(model)
    out = a.handle(WOMAN, "I am bleeding since morning", NOW)
    assert [(o.to, o.kind) for o in out] == [(WOMAN, "reply"), (MIDWIFE, "alert")]
    assert out[0].text == URGENT_REPLY
    assert out[1].text.startswith("URGENT: +233200000001 reports vaginal bleeding")
    assert model.calls == []
    assert a.store.alerts()[0]["level"] == "urgent"


def test_soon_sign():
    out = agent().handle(WOMAN, "my feet are swollen", NOW)
    assert out[0].text == SOON_REPLY and out[1].text.startswith("SOON:")


def test_danger_wins_over_medicine_question():
    out = agent().handle(WOMAN, "can i take paracetamol for headache", NOW)
    assert out[0].text == SOON_REPLY


def test_medicine_question_is_refused_without_the_model():
    model = FakeModel()
    out = agent(model).handle(WOMAN, "how many iron tablets should i take", NOW)
    assert [o.text for o in out] == [MEDICINE_REPLY] and model.calls == []


def test_question_uses_the_model_when_its_reply_passes():
    model = FakeModel(scripted=["Ginger or chamomile can help with feeling sick."])
    out = agent(model).handle(WOMAN, "i vomit every morning", NOW)
    assert out[0].text == "Ginger or chamomile can help with feeling sick."
    assert model.calls == [("i vomit every morning", ["nausea"])]


@pytest.mark.parametrize("bad", ["Take 2 tablets a day.", "Don't worry, it is normal.", "x" * 400])
def test_a_failing_model_reply_falls_back_to_the_card(bad):
    a = agent(FakeModel(scripted=[bad]))
    out = a.handle(WOMAN, "i vomit every morning", NOW)
    assert out[0].text == a.cards["nausea"].text


def test_model_errors_fall_back_to_the_card():
    a = agent(FakeModel(fail=True))
    assert a.handle(WOMAN, "heartburn at night", NOW)[0].text == a.cards["heartburn"].text


def test_unknown_question_and_greeting():
    reply = agent().handle(WOMAN, "can i dye my hair", NOW)[0].text
    assert reply == NO_CARD_REPLY and "go to the health centre NOW" in reply
    assert agent().handle(WOMAN, "good morning", NOW)[0].text == HELP_REPLY


def test_registration_commands():
    a = agent()
    assert "15 Mar 2027" in a.handle(WOMAN, "DUE 2027-03-15", NOW)[0].text
    assert a.store.woman(WOMAN)["due_date"] == "2027-03-15"
    a.handle(WOMAN, "JOIN 20", NOW)  # 20 weeks now: due in 20 weeks
    assert a.store.woman(WOMAN)["due_date"] == "2027-04-13"
    assert "DUE" in a.handle(WOMAN, "DUE tomorrow", NOW)[0].text
    a.handle(WOMAN, "STOP", NOW)
    assert a.store.woman(WOMAN)["active"] == 0


def test_every_fixed_reply_is_gsm7_and_short():
    from ancsms import agent as m
    for name in ("URGENT_REPLY", "SOON_REPLY", "MEDICINE_REPLY", "NO_CARD_REPLY", "HELP_REPLY", "STOP_REPLY",
                 "BAD_COMMAND_REPLY"):
        text = getattr(m, name)
        assert is_gsm7(text) and parts(text) <= 2, name


def test_everything_is_logged():
    a = agent()
    a.handle(WOMAN, "I am bleeding", NOW)
    log = [(m["direction"], m["kind"]) for m in a.store.messages()]
    assert log == [("in", "urgent"), ("out", "reply"), ("out", "alert")]


def test_every_sign_has_a_plain_name():
    from ancsms.agent import SIGN_NAMES
    from tests.test_eval_sets import SIGNS

    assert set(SIGN_NAMES) == SIGNS["urgent"] | SIGNS["soon"]
