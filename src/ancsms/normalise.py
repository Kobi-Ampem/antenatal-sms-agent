"""Text normalisation for SMS triage: one canonical spelling for the words the rules look for.

It changes spelling, never meaning: lower case, plain apostrophes and quotes, stretched letters
squashed ("bloood" -> "blood"), punctuation removed (apostrophes dropped, so "can't" -> "cant"),
then a word map for common misspellings, Ghanaian English and Pidgin words, and synonyms the
rules treat alike ("tummy", "stomach", "belle" -> "belly").
"""

import re

WORD_MAP = {
    # misspellings seen in SMS
    "bleedin": "bleeding", "bleding": "bleeding", "hedache": "headache", "headach": "headache",
    "conciousness": "consciousness", "concious": "conscious", "breth": "breath",
    "pls": "please", "plz": "please", "u": "you", "ur": "your", "im": "i am",
    # one word for the belly
    "belle": "belly", "tummy": "belly", "stomach": "belly", "abdomen": "belly", "abdominal": "belly",
    "womb": "belly",
    # Pidgin and Ghanaian English
    "commot": "come out", "comot": "come out", "waka": "walk", "pikin": "baby",
    # spelling variants
    "feelin": "feeling", "wata": "water", "de": "dey",
    "swolln": "swollen", "swolen": "swollen", "swolled": "swollen",
    "oedema": "edema", "labor": "labour", "foetal": "fetal",
}

_STRETCH = re.compile(r"([a-z])\1{2,}")
_NON_WORD = re.compile(r"[^a-z0-9+ ]+")


def normalise(text: str) -> str:
    t = text.lower()
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    t = _STRETCH.sub(r"\1\1", t)
    t = t.replace("'", "")
    t = _NON_WORD.sub(" ", t)
    words = [WORD_MAP.get(w, w) for w in t.split()]
    return " ".join(" ".join(words).split())
