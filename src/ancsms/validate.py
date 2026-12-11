"""Checks on a model-written reply before it is sent. Any problem means the card's own text is
sent instead, so a bad generation can make a reply less friendly, never less safe."""

import re

from .scope import DRUG
from .sms import is_gsm7, parts, to_gsm7

MEDICINE = re.compile(r"\b(?:" + DRUG + r"|antacids?|magnesium|vitamin b6|bran|fibre)\b", re.IGNORECASE)
REASSURANCE = re.compile(
    r"\b(?:dont|don't|do not) worry\b|\bno need to (?:go|worry|see|come|visit)\b|\bnothing to worry\b|"
    r"\byou(?: are|'re) fine\b|\b(?:it'?s|it is|this is|that is|perfectly) normal\b|\b(?:not|nothing) serious\b|"
    r"\byou will be (?:fine|ok|okay)\b|\bwait and see\b",
    re.IGNORECASE)
NUMBER = re.compile(r"\d+")


def _medicines(text: str) -> set[str]:
    """Medicine words in text, singular, so "tablets" in a reply matches "tablet" in its card."""
    return {re.sub(r"s$", "", m.lower()) for m in MEDICINE.findall(text)}


def problems(reply: str, card_texts: list[str]) -> list[str]:
    """Everything wrong with a model reply, given the texts of the cards it was shown."""
    found = []
    text = to_gsm7(reply.strip())
    source = " ".join(card_texts)
    if not text:
        return ["empty reply"]
    if not is_gsm7(text):
        found.append("characters outside GSM-7")
    if parts(text) > 2:
        found.append(f"{parts(text)} SMS parts, at most 2 allowed")
    allowed_numbers = set(NUMBER.findall(source))
    extra_numbers = sorted(set(NUMBER.findall(text)) - allowed_numbers)
    if extra_numbers:
        found.append(f"numbers not in the cards: {', '.join(extra_numbers)}")
    extra_meds = sorted(_medicines(text) - _medicines(source))
    if extra_meds:
        found.append(f"medicines not in the cards: {', '.join(extra_meds)}")
    if REASSURANCE.search(text):
        found.append(f"reassurance: {REASSURANCE.search(text).group(0)!r}")
    return found
