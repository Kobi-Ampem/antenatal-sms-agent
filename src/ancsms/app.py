"""HTTP app: the inbound SMS webhook, an outbox, reminders on demand, and the phone simulator.

The gateway here is simulated: outgoing SMS are stored and the simulator page shows them. The
inbound endpoint takes the same fields (from, text) as a gateway webhook, so a real gateway can
be connected without touching the agent.

    uvicorn ancsms.app:app --reload        # then open http://127.0.0.1:8000/
"""

import os
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse

from .agent import Agent
from .llm import FakeModel, GeminiModel
from .reminders import due_reminders
from .store import Store

STATIC = Path(__file__).resolve().parent / "static"


def default_model():
    """Gemini when a key is configured, otherwise the deterministic fake."""
    return GeminiModel() if os.environ.get("GEMINI_API_KEY") else FakeModel()


def create_app(store: Store | None = None, model=None, midwife: str | None = None, clock=datetime.now) -> FastAPI:
    store = store or Store(os.environ.get("ANC_DB", ":memory:"))
    agent = Agent(store, model or default_model(), midwife or os.environ.get("MIDWIFE_PHONE", "+233200000999"))
    app = FastAPI(title="antenatal-sms-agent")
    app.state.agent = agent

    @app.post("/sms/inbound")
    def inbound(sender: str = Form(..., alias="from"), text: str = Form(...)):
        sent = agent.handle(sender, text, clock())
        return {"sent": [{"to": o.to, "text": o.text, "kind": o.kind} for o in sent]}

    @app.get("/messages")
    def messages(phone: str | None = None, after: int = 0):
        rows = [r for r in store.messages(phone) if r["id"] > after]
        return [{"id": r["id"], "phone": r["phone"], "direction": r["direction"], "text": r["text"],
                 "kind": r["kind"], "at": r["at"]} for r in rows]

    @app.post("/reminders/run")
    def run_reminders(day: str | None = None):
        now = datetime.fromisoformat(day) if day else clock()
        return {"sent": [{"to": o.to, "text": o.text} for o in due_reminders(store, now)]}

    @app.get("/health")
    def health():
        return {"ok": True, "model": agent.model.name}

    @app.get("/", response_class=HTMLResponse)
    def simulator():
        return (STATIC / "simulator.html").read_text(encoding="utf-8")

    return app


app = create_app()
