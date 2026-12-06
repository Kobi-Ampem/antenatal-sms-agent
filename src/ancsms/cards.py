"""Answer cards: short, sourced replies, one per topic (cards/*.md).

Card file format: "key: value" header lines (title, keywords, source), a line "---", then the
reply text. Selection scores keyword matches on the normalised message; a phrase of several
words counts double, since it is more specific. Below MIN_SCORE no card is chosen and the agent
says it does not know.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from .normalise import normalise

CARDS_DIR = Path(__file__).resolve().parents[2] / "cards"
MAX_REPLY = 306  # two concatenated SMS of 153 GSM-7 characters
MIN_SCORE = 1


@dataclass(frozen=True)
class Card:
    id: str
    title: str
    keywords: tuple[str, ...]
    source: str
    text: str


def parse_card(card_id: str, raw: str) -> Card:
    head, _, text = raw.partition("\n---\n")
    fields = {}
    for line in head.splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    keywords = tuple(normalise(k) for k in fields["keywords"].split(",") if k.strip())
    return Card(card_id, fields["title"], keywords, fields["source"], text.strip())


def load_cards(directory: Path = CARDS_DIR) -> dict[str, Card]:
    return {p.stem: parse_card(p.stem, p.read_text(encoding="utf-8")) for p in sorted(directory.glob("*.md"))}


def score(card: Card, text: str) -> int:
    total = 0
    for kw in card.keywords:
        if re.search(rf"\b{re.escape(kw)}\b", text):
            total += 2 if " " in kw else 1
    return total


def select(message: str, cards: dict[str, Card]) -> tuple[Card | None, int]:
    """The best-matching card and its score, or (None, best score) if nothing matches enough."""
    t = normalise(message)
    ranked = sorted(((score(c, t), c.id) for c in cards.values()), reverse=True)
    best_score, best_id = ranked[0]
    if best_score < MIN_SCORE:
        return None, best_score
    return cards[best_id], best_score
