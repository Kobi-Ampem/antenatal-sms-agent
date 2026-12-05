import pytest

from ancsms.normalise import normalise


@pytest.mark.parametrize("raw, clean", [
    ("I'm BLEEDING!!", "i am bleeding"),
    ("bloood is flowing", "blood is flowing"),
    ("I can’t breathe well", "i cant breathe well"),
    ("my belle dey pain me", "my belly dey pain me"),
    ("stomach ache", "belly ache"),
    ("severe hedache", "severe headache"),
    ("fluid dey comot from my private part", "fluid dey come out from my private part"),
    ("i dey get fever and no strength to waka", "i dey get fever and no strength to walk"),
    ("fever + weakness, i cant even sit", "fever + weakness i cant even sit"),
    ("  lots   of   spaces  ", "lots of spaces"),
])
def test_normalise(raw, clean):
    assert normalise(raw) == clean


def test_stretched_letters_keep_real_double_letters():
    assert normalise("bleeeeding") == "bleeding"
    assert normalise("feeling") == "feeling"
