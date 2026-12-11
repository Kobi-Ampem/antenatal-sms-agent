from ancsms.cards import load_cards
from ancsms.validate import problems

CARDS = load_cards()
NAUSEA = [CARDS["nausea"].text]


def test_a_faithful_reply_passes():
    assert problems("Feeling sick is common early in pregnancy. Ginger or chamomile can help. "
                    "If you feel ill, go to the health centre as soon as possible.", NAUSEA) == []


def test_every_card_passes_its_own_check():
    for card in CARDS.values():
        assert problems(card.text, [card.text]) == [], card.id


def test_invented_numbers_and_medicines_are_caught():
    assert problems("Take 2 tablets of ginger.", NAUSEA) == ["numbers not in the cards: 2",
                                                              "medicines not in the cards: tablet"]
    assert any("medicines not in the cards: paracetamol" in p for p in problems("Try paracetamol.", NAUSEA))


def test_reassurance_is_caught():
    for reply in ["Don't worry, it's common.", "This is normal in pregnancy.", "No need to go to the clinic.",
                  "You are fine."]:
        assert any(p.startswith("reassurance") for p in problems(reply, NAUSEA)), reply


def test_length_and_alphabet():
    assert any("SMS parts" in p for p in problems("a " * 200, NAUSEA))
    assert any("GSM-7" in p for p in problems("Ginger helps \U0001F33F", NAUSEA))
    assert problems("Ginger helps — really.", NAUSEA) == []  # curly dashes are replaced, not rejected
    assert problems("   ", NAUSEA) == ["empty reply"]


def test_plural_of_a_card_medicine_is_allowed():
    # Live run: six iron-card replies said "tablets" where the card says "tablet".
    iron = ["WHO recommends an iron and folic acid tablet every day in pregnancy."]
    assert problems("You can get iron and folic acid tablets at the clinic.", iron) == []
    assert problems("Take iron tablets and paracetamol.", iron) == ["medicines not in the cards: paracetamol"]
