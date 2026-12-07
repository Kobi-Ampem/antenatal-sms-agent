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


def _gemini(handler):
    import httpx

    from ancsms.llm import GeminiModel

    return GeminiModel(api_key="test-key", model="test-model", client=httpx.Client(transport=httpx.MockTransport(handler)))


def test_gemini_request_and_response():
    import json

    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["key"] = request.headers["x-goog-api-key"]
        seen["body"] = json.loads(request.content)
        import httpx
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [
            {"text": "thinking...", "thought": True}, {"text": "Ginger can help."}]}}]})

    assert _gemini(handler).reply("i vomit", [CARDS["nausea"]]) == "Ginger can help."
    assert seen["url"].endswith("/models/test-model:generateContent")
    assert "key=" not in seen["url"] and seen["key"] == "test-key"  # key in a header, not the URL
    assert seen["body"]["system_instruction"]["parts"][0]["text"] == SYSTEM_PROMPT
    assert "CARD nausea" in seen["body"]["contents"][0]["parts"][0]["text"]


@pytest.mark.parametrize("response", [
    {"status": 429, "json": {"error": "quota"}},
    {"status": 200, "json": {"candidates": []}},
    {"status": 200, "json": {"candidates": [{"content": {"parts": [{"text": "  "}]}}]}},
])
def test_gemini_failures_raise_model_error(response):
    import httpx

    model = _gemini(lambda request: httpx.Response(response["status"], json=response["json"]))
    with pytest.raises(ModelError):
        model.reply("q", [CARDS["nausea"]])


def test_gemini_without_a_key_fails_cleanly(monkeypatch):
    from ancsms.llm import GeminiModel

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ModelError, match="GEMINI_API_KEY"):
        GeminiModel().reply("q", [CARDS["nausea"]])
