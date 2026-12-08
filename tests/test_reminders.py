from datetime import date, datetime, timedelta

from ancsms.reminders import CONTACT_WEEKS, contact_date, due_reminders
from ancsms.sms import is_gsm7, parts
from ancsms.store import Store

DUE = date(2027, 3, 15)


def test_contact_dates_follow_the_who_schedule():
    assert CONTACT_WEEKS == (12, 20, 26, 30, 34, 36, 38, 40)
    assert contact_date(DUE, 40) == DUE
    assert contact_date(DUE, 38) == DUE - timedelta(weeks=2)


def test_each_reminder_once_and_on_time():
    store = Store()
    joined = datetime(2026, 11, 1, 9, 0)
    store.register("+1", DUE, joined)
    sent = []
    day = joined
    while day.date() <= DUE:
        sent += [(day.date(), o.text) for o in due_reminders(store, day)]
        sent += [(day.date(), o.text) for o in due_reminders(store, day)]  # a second run sends nothing
        day += timedelta(days=1)
    weeks = [int(t.split("your ")[1].split("-week")[0]) for _, t in sent]
    # She joined at about 21 weeks: the 12- and 20-week contacts had passed.
    assert weeks == [26, 30, 34, 36, 38, 40]
    for (day_sent, text), week in zip(sent, weeks):
        assert (contact_date(DUE, week) - day_sent).days == 3
        assert is_gsm7(text) and parts(text) == 1


def test_stopped_women_get_nothing():
    store = Store()
    store.register("+1", DUE, datetime(2026, 11, 1))
    store.stop("+1")
    assert due_reminders(store, datetime.combine(contact_date(DUE, 30) - timedelta(days=3), datetime.min.time())) == []
