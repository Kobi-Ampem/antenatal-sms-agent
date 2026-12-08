"""Check-up reminders on the WHO 2016 schedule (recommendation E.7): contacts by 12 weeks and at
20, 26, 30, 34, 36, 38 and 40 weeks. A reminder goes out REMIND_DAYS before each contact, once."""

from datetime import date, datetime, timedelta

from .agent import Outgoing
from .store import Store

CONTACT_WEEKS = (12, 20, 26, 30, 34, 36, 38, 40)
REMIND_DAYS = 3


def contact_date(due: date, week: int) -> date:
    """The day she reaches `week` weeks, counting back from a 40-week due date."""
    return due - timedelta(weeks=40 - week)


def due_reminders(store: Store, now: datetime) -> list[Outgoing]:
    """Reminders to send now. Contacts already passed when she registered are skipped, and each
    reminder is recorded so a second call on the same day sends nothing."""
    out = []
    today = now.date()
    for w in store.active_women():
        due = date.fromisoformat(w["due_date"])
        joined = datetime.fromisoformat(w["joined_at"]).date()
        for week in CONTACT_WEEKS:
            visit = contact_date(due, week)
            remind_on = visit - timedelta(days=REMIND_DAYS)
            if remind_on <= today <= visit and visit >= joined and store.mark_reminder(w["phone"], week, now):
                text = (f"Reminder: your {week}-week antenatal check-up is due on {visit.strftime('%d %b')}. "
                        "Please bring your maternal record book.")
                store.log(w["phone"], "out", text, "reminder", now)
                out.append(Outgoing(w["phone"], text, "reminder"))
    return out
