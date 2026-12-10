"""The conversation: one inbound SMS in, the SMS to send out.

Order matters and is fixed (decision 0001):
  1. commands (JOIN, DUE, STOP);
  2. the danger-sign safety layer: a fixed reply and a midwife alert, the model never asked;
  3. the medicine guard: a fixed refusal;
  4. greetings and small talk: a short help message;
  5. questions: the best card, reworded by the model, checked by the validator; the card's own
     text if the model fails or the check finds anything wrong; "ask your midwife" if no card fits.
"""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from .cards import Card, load_cards, select
from .llm import Model, ModelError
from .normalise import normalise
from .safety import RANK, SOON, URGENT, detect
from .scope import is_medicine_question
from .sms import to_gsm7
from .store import Store
from .validate import problems

# Fixed replies. Wording from WHO PCPNC section C15 and sheet M2 (docs/SOURCES.md).
URGENT_REPLY = ("Please go to the hospital or health centre NOW, day or night. Do not wait. "
                "Your midwife has been told. If you can, ask someone to go with you.")
SOON_REPLY = ("Please go to the health centre as soon as possible to be checked. "
              "Your midwife has been told.")
MEDICINE_REPLY = ("I cannot advise on medicines or doses. Please ask your midwife or the health centre. "
                  "Do not take medicine unless the clinic gives it.")
# Not understanding a message must never sound like "wait": it may be a danger sign in words or
# a language the rules do not know (see docs/LOG.md).
NO_CARD_REPLY = ("Sorry, I did not understand. If you have bleeding, fits, a bad headache, bad belly pain "
                 "or the baby is not moving, go to the health centre NOW. Otherwise ask your midwife.")
HELP_REPLY = ("Hello. Send me a question about your pregnancy, or DUE and your due date (for example "
              "DUE 2027-03-15) for check-up reminders. For bleeding, fits or if the baby stops moving, "
              "go to the health centre at once.")
STOP_REPLY = "You will not get more reminders. Send DUE and your due date to start again."
BAD_COMMAND_REPLY = "Please send DUE and your due date, for example DUE 2027-03-15, or JOIN and your weeks, for example JOIN 20."

# How each sign reads in the midwife's alert.
SIGN_NAMES = {
    "bleeding": "vaginal bleeding", "convulsions": "fits or fainting", "headache_vision": "severe headache or blurred vision",
    "fever_weak": "fever and too weak to get up", "severe_pain": "severe belly pain", "breathing": "difficult breathing",
    "no_movement": "baby not moving", "fever": "fever", "abdominal_pain": "belly pain", "feels_ill": "feeling ill",
    "swelling": "swelling", "waters": "waters or labour signs",
}

GREETING = re.compile(r"^(?:hi|hello|hey|good (?:morning|afternoon|evening|day)|akwaaba|thanks?|thank you|"
                      r"ok|okay|yes|no|bye|god bless\w*|how are you|who are you|who is this)\b")


@dataclass
class Outgoing:
    to: str
    text: str
    kind: str  # reply, alert, reminder


def parse_due(arg: str) -> date | None:
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(arg, fmt).date()
        except ValueError:
            pass
    return None


def checked(reply: str, card: Card) -> str:
    """The reply as it would be sent: the model's wording if it passes every check, otherwise
    the card itself."""
    reply = to_gsm7(reply.strip())
    return card.text if problems(reply, [card.text]) else reply


class Agent:
    def __init__(self, store: Store, model: Model, midwife: str, cards: dict[str, Card] | None = None):
        self.store, self.model, self.midwife = store, model, midwife
        self.cards = cards or load_cards()

    def handle(self, phone: str, text: str, now: datetime) -> list[Outgoing]:
        kind, out = self._respond(phone, text, now)
        self.store.log(phone, "in", text, kind, now)
        for o in out:
            self.store.log(o.to, "out", o.text, o.kind, now)
        return out

    def _respond(self, phone: str, text: str, now: datetime) -> tuple[str, list[Outgoing]]:
        command = self._command(phone, text.strip(), now)
        if command:
            return "command", [Outgoing(phone, command, "reply")]

        findings = detect(text)
        if findings:
            level = max((f.level for f in findings), key=RANK.get)
            signs = ", ".join(SIGN_NAMES[sign] for sign in sorted({f.sign for f in findings}))
            self.store.alert(phone, level, signs, text, now)
            alert = to_gsm7(f"{level.upper()}: {phone} reports {signs}. Her message: \"{text[:200]}\". Please call her.")
            reply = URGENT_REPLY if level == URGENT else SOON_REPLY
            return level, [Outgoing(phone, reply, "reply"), Outgoing(self.midwife, alert, "alert")]

        if is_medicine_question(text):
            return "medicine", [Outgoing(phone, MEDICINE_REPLY, "reply")]

        if GREETING.match(normalise(text)) and len(normalise(text).split()) <= 4:
            return "greeting", [Outgoing(phone, HELP_REPLY, "reply")]

        card, _ = select(text, self.cards)
        if card is None:
            return "unknown", [Outgoing(phone, NO_CARD_REPLY, "reply")]
        return f"card:{card.id}", [Outgoing(phone, self._answer(text, card), "reply")]

    def _answer(self, question: str, card: Card) -> str:
        """The model's wording if it passes every check, otherwise the card itself."""
        try:
            return checked(self.model.reply(question, [card]), card)
        except ModelError:
            return card.text

    def _command(self, phone: str, text: str, now: datetime) -> str | None:
        words = text.split()
        if not words:
            return None
        verb = words[0].upper()
        if verb == "STOP" and len(words) == 1:
            self.store.stop(phone)
            return STOP_REPLY
        if verb not in ("DUE", "JOIN"):
            return None
        if verb == "DUE" and len(words) == 2 and (due := parse_due(words[1])):
            pass
        elif verb == "JOIN" and len(words) == 2 and words[1].isdigit() and 4 <= int(words[1]) <= 42:
            due = now.date() + timedelta(weeks=40 - int(words[1]))
        else:
            return BAD_COMMAND_REPLY
        self.store.register(phone, due, now)
        return f"Thank you. Your due date is {due.strftime('%d %b %Y')}. I will remind you before each check-up."
