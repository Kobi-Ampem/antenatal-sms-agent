import pytest

from ancsms.cards import load_cards
from ancsms.llm import SYSTEM_PROMPT, FakeModel, ModelError, user_prompt

CARDS = load_cards()


def test_prompt_shows_only_the_given_cards():
    prompt = user_prompt("i vomit a lot", [CARDS["nausea"]])
    assert "CARD nausea" in prompt and CARDS["nausea"].text in prompt
    assert "CARD heartburn" not in prompt
    assert "ONLY the information in the cards" in SYSTEM_PROMPT


def test_fake_model_scripts_then_echoes_the_card():
    model = FakeModel(scripted=["first"])
    assert model.reply("q", [CARDS["nausea"]]) == "first"
    assert model.reply("q", [CARDS["nausea"]]) == CARDS["nausea"].text
    assert model.calls == [("q", ["nausea"]), ("q", ["nausea"])]
    with pytest.raises(ModelError):
        FakeModel(fail=True).reply("q", [CARDS["nausea"]])
