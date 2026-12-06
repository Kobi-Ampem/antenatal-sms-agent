import pytest

from ancsms.cards import MAX_REPLY, load_cards, select

CARDS = load_cards()


def test_every_card_is_complete_and_fits_two_sms():
    assert len(CARDS) == 15
    for card in CARDS.values():
        assert card.title and card.keywords and card.text, card.id
        assert card.source.startswith(("WHO", "PCPNC")), card.id
        assert len(card.text) <= MAX_REPLY, (card.id, len(card.text))


def test_no_card_gives_a_dose():
    # Doses come only from the midwife (docs/SOURCES.md).
    import re
    for card in CARDS.values():
        assert not re.search(r"\d+\s*(mg|g|ml|tablets? a day|times a day)\b", card.text, re.I), card.id


@pytest.mark.parametrize("message, card_id", [
    ("when is my next antenatal visit", "anc_schedule"),
    ("i vomit every morning", "nausea"),
    ("leg cramps at night", "leg_cramps"),
    ("what should i bring for delivery", "birth_plan"),
    ("what are the danger signs", "danger_signs_info"),
])
def test_select(message, card_id):
    card, _ = select(message, CARDS)
    assert card is not None and card.id == card_id


def test_unknown_question_gets_no_card():
    card, best = select("can i dye my hair", CARDS)
    assert card is None and best == 0
