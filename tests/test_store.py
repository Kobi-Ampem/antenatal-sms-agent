from datetime import date, datetime

from ancsms.store import Store

NOW = datetime(2026, 11, 24, 9, 0)


def test_register_update_and_stop():
    s = Store()
    s.register("+233200000001", date(2027, 3, 15), NOW)
    s.register("+233200000001", date(2027, 3, 20), NOW)  # a new due date replaces the old one
    assert s.woman("+233200000001")["due_date"] == "2027-03-20"
    assert len(s.active_women()) == 1
    s.stop("+233200000001")
    assert s.active_women() == [] and s.woman("+233200000001")["active"] == 0


def test_messages_alerts_and_reminders():
    s = Store()
    s.log("+1", "in", "hello", "other", NOW)
    s.log("+2", "in", "i am bleeding", "urgent", NOW)
    assert [m["text"] for m in s.messages("+2")] == ["i am bleeding"]
    s.alert("+2", "urgent", "bleeding", "i am bleeding", NOW)
    assert s.alerts()[0]["signs"] == "bleeding"
    assert s.mark_reminder("+1", 20, NOW) is True
    assert s.mark_reminder("+1", 20, NOW) is False  # never twice


def test_store_on_disk(tmp_path):
    path = str(tmp_path / "anc.sqlite3")
    Store(path).register("+1", date(2027, 1, 1), NOW)
    assert Store(path).woman("+1")["due_date"] == "2027-01-01"
