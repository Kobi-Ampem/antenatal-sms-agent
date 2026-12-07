"""Language model access. The agent only needs one call: write a short reply to a question
from the given cards. Tests use FakeModel; the real one is GeminiModel."""

from typing import Protocol

from .cards import Card

SYSTEM_PROMPT = """You answer SMS questions from pregnant women in Ghana for an antenatal care service.
Use ONLY the information in the cards you are given. Do not add facts, numbers, medicines or doses
that are not in the cards. Never say "don't worry", that something is normal, or that there is no
need to see a health worker. Write plain, simple English in at most 300 characters, with no emoji.
If the cards do not answer the question, reply exactly: Please ask your midwife at your next check-up."""


def user_prompt(question: str, cards: list[Card]) -> str:
    shown = "\n\n".join(f"CARD {c.id} ({c.title}):\n{c.text}" for c in cards)
    return f"Cards:\n{shown}\n\nQuestion from the woman:\n{question}\n\nYour SMS reply:"


class ModelError(Exception):
    """The model could not produce a reply (network, quota, bad response)."""


class Model(Protocol):
    name: str

    def reply(self, question: str, cards: list[Card]) -> str: ...


class FakeModel:
    """Deterministic stand-in: returns scripted replies in order, then the first card's text."""

    name = "fake"

    def __init__(self, scripted: list[str] | None = None, fail: bool = False):
        self.scripted = list(scripted or [])
        self.fail = fail
        self.calls: list[tuple[str, list[str]]] = []

    def reply(self, question: str, cards: list[Card]) -> str:
        self.calls.append((question, [c.id for c in cards]))
        if self.fail:
            raise ModelError("fake model set to fail")
        if self.scripted:
            return self.scripted.pop(0)
        return cards[0].text
