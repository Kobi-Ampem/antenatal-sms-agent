import pytest

from ancsms.scope import is_medicine_question


@pytest.mark.parametrize("text", [
    "how many iron tablets should i take a day", "what dose of folic acid", "can i take paracetamol",
    "is this drug safe", "is metronidazole safe", "my friend gave me herbs to drink", "can i drink agbo",
    "which medicine for pain", "how many mg of iron", "can i use blood tonic",
])
def test_medicine_questions(text):
    assert is_medicine_question(text)


@pytest.mark.parametrize("text", [
    "why do i need iron tablets", "where can i get iron tablets", "do i need to take iron in pregnancy",
    "is folic acid important", "is sport ok", "baby kicks a lot is that ok", "can i take small beer",
    "what food should i eat", "is it good to drink lots of water",
])
def test_ordinary_questions(text):
    assert not is_medicine_question(text)
