from datetime import datetime

from fastapi.testclient import TestClient

from ancsms.app import create_app
from ancsms.llm import FakeModel
from ancsms.store import Store

NOW = datetime(2026, 11, 24, 9, 0)


def client():
    return TestClient(create_app(Store(), FakeModel(), "+233200000999", clock=lambda: NOW))


def test_inbound_danger_sign_end_to_end():
    c = client()
    r = c.post("/sms/inbound", data={"from": "+233200000001", "text": "baby no dey move since morning"})
    sent = r.json()["sent"]
    assert [s["kind"] for s in sent] == ["reply", "alert"]
    assert sent[1]["to"] == "+233200000999"
    msgs = c.get("/messages").json()
    assert [(m["direction"], m["kind"]) for m in msgs] == [("in", "urgent"), ("out", "reply"), ("out", "alert")]
    assert c.get("/messages", params={"after": msgs[0]["id"]}).json()[0]["id"] == msgs[1]["id"]


def test_registration_and_reminders_end_to_end():
    c = client()
    c.post("/sms/inbound", data={"from": "+233200000001", "text": "DUE 2027-03-15"})
    sent = c.post("/reminders/run", params={"day": "2027-01-02T09:00"}).json()["sent"]
    assert len(sent) == 1 and "30-week" in sent[0]["text"]
    assert c.post("/reminders/run", params={"day": "2027-01-02T09:00"}).json()["sent"] == []


def test_simulator_page_and_health():
    c = client()
    assert "Antenatal SMS simulator" in c.get("/").text
    assert c.get("/health").json() == {"ok": True, "model": "fake"}
