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


class GeminiModel:
    """Gemini through the generateContent REST endpoint.

    The key comes from GEMINI_API_KEY and is sent in a header, never in the URL, so it does not
    end up in logs. The default model is one Google lists on its free tier (checked 24 Nov 2026);
    override it with GEMINI_MODEL. Only synthetic test messages are ever sent: the free tier's
    data terms allow Google to use what it receives.
    """

    URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    DEFAULT_MODEL = "gemini-3.1-flash-lite"

    def __init__(self, api_key: str | None = None, model: str | None = None, client=None, timeout: float = 15.0):
        import os

        import httpx

        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        self.name = model or os.environ.get("GEMINI_MODEL", self.DEFAULT_MODEL)
        self.client = client or httpx.Client(timeout=timeout)

    def reply(self, question: str, cards: list[Card]) -> str:
        if not self.api_key:
            raise ModelError("GEMINI_API_KEY is not set")
        body = {
            "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt(question, cards)}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1024},
        }
        try:
            response = self.client.post(self.URL.format(model=self.name), json=body,
                                        headers={"x-goog-api-key": self.api_key})
        except Exception as e:  # network errors of any kind
            raise ModelError(f"request failed: {type(e).__name__}") from e
        if response.status_code != 200:
            raise ModelError(f"HTTP {response.status_code}")
        try:
            parts = response.json()["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError, ValueError) as e:
            raise ModelError("unexpected response shape") from e
        # Thinking models may return thought parts first; only the answer parts are the reply.
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        if not text.strip():
            raise ModelError("empty reply")
        return text.strip()
