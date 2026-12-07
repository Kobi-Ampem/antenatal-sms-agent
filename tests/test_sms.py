from ancsms.cards import load_cards
from ancsms.sms import is_gsm7, parts, to_gsm7


def test_gsm7_sizes():
    assert parts("a" * 160) == 1
    assert parts("a" * 161) == 2
    assert parts("a" * 306) == 2
    assert parts("a" * 307) == 3
    assert parts("[" * 80) == 1 and parts("[" * 81) == 2  # extended characters count double


def test_one_emoji_switches_to_ucs2():
    assert not is_gsm7("ok \U0001F44D")
    assert parts("a" * 69 + "\U0001F44D") == 2  # an emoji is two UTF-16 units


def test_typographic_characters_are_replaced():
    text = to_gsm7("Don’t “wait” — go now…")
    assert text == "Don't \"wait\" - go now..." and is_gsm7(text)


def test_every_card_is_gsm7_and_at_most_two_parts():
    for card in load_cards().values():
        assert is_gsm7(card.text), card.id
        assert parts(card.text) <= 2, card.id
