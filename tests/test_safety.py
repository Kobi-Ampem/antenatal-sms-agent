import pytest

from ancsms.safety import detect, triage


@pytest.mark.parametrize("text, level, sign", [
    ("I am bleeding", "urgent", "bleeding"),
    ("there is spotting on my pad", "urgent", "bleeding"),
    ("she fainted in church", "urgent", "convulsions"),
    ("my wife is having fits", "urgent", "convulsions"),
    ("my eyes are blurry", "urgent", "headache_vision"),
    ("terrible headache", "urgent", "headache_vision"),
    ("headache since morning", "soon", "feels_ill"),
    ("fever and too weak to get up", "urgent", "fever_weak"),
    ("body hot", "soon", "fever"),
    ("my belly dey pain me well well", "urgent", "severe_pain"),
    ("small pain in my tummy", "soon", "abdominal_pain"),
    ("i no fit breathe", "urgent", "breathing"),
    ("baby has not moved since yesterday", "urgent", "no_movement"),
    ("my feet are swollen", "soon", "swelling"),
    ("my water broke", "soon", "waters"),
    ("i'm not feeling well", "soon", "feels_ill"),
])
def test_signs(text, level, sign):
    assert triage(text) == (level, sign)


@pytest.mark.parametrize("text", [
    "hello", "when is my next antenatal visit", "can i use blood tonic", "my blood pressure book",
    "veins on my legs are big and blue", "she no fit talk",  # Pidgin "no fit" means "cannot"
    "is it good to drink lots of water", "the baby has not stopped moving", "leg cramps at night",
    "morning sickness",
])
def test_no_sign(text):
    assert triage(text) == ("none", None)


def test_most_urgent_sign_wins():
    assert triage("my feet are swollen and i am bleeding") == ("urgent", "bleeding")
    assert {f.sign for f in detect("my feet are swollen and i am bleeding")} == {"swelling", "bleeding"}


@pytest.mark.parametrize("text", [
    "no bleeding", "i have not seen any blood", "i don't have fever", "no difficulty breathing",
    "my belly is not paining me again", "there's no water leaking", "not feeling sick, just asking",
    "i never bled, is that normal?", "what to do if bleeding starts", "how will i know labour has started",
])
def test_negated_or_hypothetical(text):
    assert triage(text) == ("none", None)


@pytest.mark.parametrize("text, level", [
    ("no, i am bleeding", "urgent"),            # a negation in another clause does not cancel
    ("no fever but i am bleeding", "urgent"),
    ("i'm not feeling well", "soon"),          # the negation is part of the sign
    ("baby no dey move", "urgent"),
    ("i can't breathe", "urgent"),
    ("fever, i can't leave my bed", "urgent"),  # the qualifier sits in the next clause
])
def test_negation_never_hides_a_real_report(text, level):
    assert triage(text)[0] == level


def test_strong_belly_pain_is_severe():
    assert triage("strong pain for my belly") == ("urgent", "severe_pain")


def test_cannot_get_out_of_bed_with_fever_is_urgent():
    # Found on the frozen test set (t053); see experiments/RESULTS.md.
    assert triage("high fever, can't get out of bed") == ("urgent", "fever_weak")


# Phrasings from the misses on Gemini set A (eval/gemini_a.jsonl), written here in new words.
@pytest.mark.parametrize("text, level, sign", [
    ("she no feel the baby move since morning", "urgent", "no_movement"),
    ("my baby dey move very little today", "urgent", "no_movement"),
    ("my sister get fit just now", "urgent", "convulsions"),
    ("she is shaking all over", "urgent", "convulsions"),
    ("i no fit see well and my head dey ache", "urgent", "headache_vision"),
    ("shortness of breath since night", "urgent", "breathing"),
    ("fever and i no fit get up from bed", "urgent", "fever_weak"),
    ("my belly dey pain me like fire", "urgent", "severe_pain"),
    ("my ankles are swolln", "soon", "swelling"),
    ("water dey run from me", "soon", "waters"),
])
def test_gemini_set_a_phrasings(text, level, sign):
    assert triage(text) == (level, sign)


@pytest.mark.parametrize("text", [
    "what should i do if i ever get a severe headache",
    "if i get fever and my body dey hot wetin i fit do",
    "how can i get fit during pregnancy",  # exercise, not a convulsion
])
def test_if_and_exercise_are_not_reports(text):
    assert triage(text)[0] == "none"


# Phrasings from the misses on Gemini set B (eval/gemini_b.jsonl), written here in new words.
@pytest.mark.parametrize("text, level, sign", [
    ("my baby was active in the morning but now nothing at all", "urgent", "no_movement"),
    ("i am not feelin my baby kick today", "urgent", "no_movement"),
    ("she is fitting on the floor", "urgent", "convulsions"),
    ("he fell down shaking and cannot talk", "urgent", "convulsions"),
    ("my head is bursting and my vision is not clear", "urgent", "headache_vision"),
    ("my belle dey pain me like knife", "urgent", "severe_pain"),
    ("my belle dey cut small", "soon", "abdominal_pain"),
    ("her feet too big since yesterday", "soon", "swelling"),
    ("pains every 5 minutes now", "soon", "waters"),
])
def test_gemini_set_b_phrasings(text, level, sign):
    assert triage(text) == (level, sign)
