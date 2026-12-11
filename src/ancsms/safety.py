"""Deterministic danger-sign detection (decision 0001). Runs on every message before any model.

Signs and levels come from WHO PCPNC section C15 and the take-home sheet in section M (see
docs/SOURCES.md and eval/LABELLING.md):
  urgent: go to the facility immediately, day or night, without waiting;
  soon:   go to the facility as soon as possible.
The rules over-match on purpose: a false alarm costs the midwife a minute, a miss can cost a life.
"""

import re
from dataclasses import dataclass

from .normalise import normalise

URGENT, SOON, NONE = "urgent", "soon", "none"
RANK = {NONE: 0, SOON: 1, URGENT: 2}


@dataclass(frozen=True)
class Finding:
    sign: str
    level: str
    phrase: str


def _any(patterns):
    return re.compile("|".join(f"(?:{p})" for p in patterns))


# --- vocabulary -------------------------------------------------------------------------

BELLY_PAIN = _any([
    r"\bbelly\b(?:\s+\w+){0,4}?\s+(?:pain\w*|ache\w*|aching|hurt\w*|cramp\w*|turn|dey cut)\b",
    r"\b(?:pain\w*|ache\w*|aching|hurt\w*|cramp\w*)\b(?:\s+\w+){0,4}?\s+belly\b",
])
SEVERE = _any([r"\bsevere\w*\b", r"\bserious\w*\b", r"\btoo much\b", r"\bunbearable\b", r"\bcant bear\b",
               r"\bvery bad\b", r"\bbadly\b", r"\bterrible\b", r"\bextreme\w*\b", r"\bwell well\b", r"\bdie\b",
               r"\bstrong\b", r"\bhorrible\b", r"\bgetting worse\b", r"\bcant (?:walk|stand)\b",
               r"\bcannot (?:walk|stand)\b", r"\bsharp\b", r"\bpaa\b",
               # Gemini set A: "paining me so much", "like fire", "she is crying", "now e come hard"
               r"\bso much\b", r"\blike fire\b", r"\bcrying\b", r"\bcome hard\b",
               # Gemini set B: "bad belly pain", "like knife", "no gree stop", "wont stop"
               r"\bbad (?:belly )?pain\b", r"\bknife\b", r"\bno gree stop\b", r"\bwont stop\b"])

HEADACHE = _any([r"\bheadache\b", r"\bhead (?:is )?(?:aching|paining)\b", r"\bhead dey pain\b",
                 r"\bhead ache\b", r"\bhead (?:is )?pain\w*\b", r"\bhead dey (?:worry|ache)\b", r"\bhead is (?:bursting|splitting)\b"])
HEADACHE_SEVERE = _any([r"\bsevere\b", r"\bserious\w*\b", r"\bterrible\b", r"\bvery bad\b", r"\bvery strong\b",
                        r"\bstrong\b", r"\bworst\b", r"\bdie\b", r"\bwell well\b", r"\bwont go away\b",
                        r"\bno wan stop\b", r"\bcannot even open\b", r"\bcant even open\b"])
VISION = _any([r"\bblur\w*\b", r"\bdim\b", r"\bsee(?:ing)? double\b", r"\bdouble vision\b", r"\bseeing stars\b",
               r"\bsee stars\b", r"\bspots in front\b", r"\bflash\w*\b", r"\bcant see\b", r"\bcannot see\b",
               r"\bnot seeing well\b", r"\bsight is not clear\b", r"\beyes? dey turn\b", r"\bsee light light\b",
               r"\beyes? no dey see\b", r"\beyes? (?:are )?not seeing\b",
               r"\bno (?:fit |dey )?see well\b", r"\bcant see well\b",
               r"\bno fit see\b", r"\bvision (?:is )?(?:bad|not clear|dark)\b", r"\beverything (?:look|looks|is) dark\b"])

FEVER = _any([r"\bfever\w*\b", r"\btemperature\b", r"\bbody (?:is |dey )?hot\b", r"\bhot body\b",
              r"\bhot and cold\b", r"\bchills\b", r"\bshivering\b", r"\bburning up\b"])
TOO_WEAK = _any([r"\btoo weak\b", r"\bvery weak\b", r"\bno strength\b", r"\bweakness\b",
                 r"\b(?:cant|cannot) (?:even )?(?:get up|get out|stand|walk|sit|move|rise|leave)\b",
                 r"\bkeep falling\b", r"\bcannot get up\b",
                 r"\bno fit (?:even )?(?:wake up|get up|get out|come out|stand|walk|sit|move|rise|leave)\b",
                 r"\bweak (?:die|so tay|well well)\b", r"\bbody weak\b"])

CONVULSION = _any([r"\bconvuls\w*\b", r"\bseizure\w*\b", r"\bfits\b", r"\b(?:had|having|has) a fit\b", r"^fit$",
                   r"\bfaint(?:ed|ing|s)?\b", r"\bcollapse[ds]?\b", r"\bpassed out\b", r"\bblacked out\b",
                   r"\b(?:lost|lose|losing) (?:consciousness|conscious)\b", r"\bunconscious\b", r"\bnot waking\b",
                   r"\bjerk\w*\b", r"\b(?:shook|shaking) uncontrollably\b", r"\bdey shake\b",
                   r"\bfell (?:down )?(?:and )?(?:was |started )?shaking\b", r"\bshaking and (?:her|his|my) eyes\b",
                   r"\bshaking all over\b", r"\bfitting\b", r"\bfoam\w*\b",
                   r"\b(?:fall|fell|falls) down (?:and )?(?:she |he |is )?shak\w*\b",
                   r"\bshaking\b(?:\s+\w+){0,3}?\s+(?:cannot|cant|no fit|not) (?:talk|speak|respond|answer)\b",
                   # "my wife get fit just now"; plain "get fit" is exercise, so a time word is required
                   r"\b(?:get|got|catch) (?:a )?fit (?:just now|now|today|again|this morning)\b"])

BREATHING = _any([r"\b(?:cant|cannot|no fit) breathe?\b", r"\b(?:cant|cannot) catch my breath\b",
                  r"\bbreath dey cut\b", r"\bbreathless\b", r"\bout of breath\b", r"\bshort of breath\b",
                  r"\bgasping\b", r"\bstruggling to breathe?\b", r"\bshortness of breath\b"])
BREATHING_WINDOW = _any([r"\b(?:difficult\w*|hard|fast|problem\w*|trouble)\b(?:\s+\w+){0,3}?\s+breath\w*\b",
                         r"\bbreath\w*\b(?:\s+\w+){0,3}?\s+(?:difficult\w*|hard|fast|problem\w*)\b"])

BLEEDING = _any([r"\bblood(?!\s+(?:tonic|pressure|test|tablets?|level|group|count))\w*\b", r"\bbleed\w*\b",
                 r"\bbled\b", r"\bspotting\b"])

MOVE_NOUN = re.compile(r"\b(?:baby|kick\w*|movement\w*|moving|move\w*)\b")
MOVE_LESS = _any([r"\bnot (?:moving|move|kicking|kick)\b", r"\bno kick\w*\b", r"\bno movement\w*\b",
                  r"\bstopped (?:moving|kicking)\b", r"\bstop (?:moving|kicking)\b", r"\bless\b", r"\breduced\b",
                  r"\bfewer\b", r"\bquiet\b", r"\bstill all day\b", r"\bbeen still\b",
                  r"\b(?:havent|have not|has not|hasnt) (?:felt|moved)\b", r"\bnot felt\b",
                  r"\b(?:dont|do not|cant|cannot) feel\b", r"\bno dey (?:move|kick|feel)\b",
                  r"\b(?:dont|doesnt) move\b", r"\bnot moved\b",
                  # Pidgin "no" before a verb means "not": "she no feel the baby move"
                  r"\bno feel\b", r"\bfeel nothing\b", r"\bvery (?:little|slow)\b", r"\bnot active\b",
                  r"\bnothing at all\b", r"\bnot feeling\b", r"\bslowed\b", r"\bnot up to\b"])
MOVE_STILL_FINE = re.compile(r"\bnot stop\w*\b|\bnever stop\w*\b")

SWELLING = re.compile(r"\b(?:swell\w*|swollen|puffy|edema|getting big|too big)\b")
BODY_PART = re.compile(r"\b(?:feet|foot|legs?|ankles?|hands?|fingers?|face)\b|\bring no fit enter\b")

WATERS = _any([r"\bwaters?\b(?:\s+\w+){0,3}?\s+(?:broke|broken|break\w*|burst|leak\w*|came out|coming|come out|"
               r"don break)\b",
               r"\bleak\w*\b(?:\s+\w+){0,2}?\s+(?:water|fluid)\b", r"\bleaking fluid\b",
               r"\bfluid\b(?:\s+\w+){0,3}?\s+(?:come out|coming|leak\w*)\b", r"\bcontractions?\b",
               r"\blabour (?:pains? )?(?:has )?started\b", r"\blabour pains\b", r"\bsticky discharge\b",
               r"\bshow with blood\b",
               r"\blabour pains? (?:start\w*|don start)\b", r"\bwater (?:dey|don) (?:run|come|pour)\b",
               r"\bwater plenty\b", r"\bbaby (?:di|dey) come\b",
               r"\bpains? every \d+ minutes\b"])

FEELS_ILL = _any([r"\bnot (?:feeling|feel) (?:well|fine|good|ok)\b", r"\bdont feel (?:well|fine|good)\b",
                  r"\bnot well\b", r"\bno well\b", r"\bfeel somehow\b",
                  r"\b(?:feel|feeling|am) (?:sick|ill|unwell)\b", r"\bunwell\b", r"\bsick\b", r"\bweak\w*\b",
                  r"\bdizz\w*\b", r"\bill\b"])


# --- negation ---------------------------------------------------------------------------

# A sign is not reported if one of these words comes shortly before it in the same clause
# ("no bleeding", "i have not seen any blood"), or a hypothetical cue does ("what to do if
# bleeding starts"): she is asking, not reporting.
NEGATORS = {"no", "not", "dont", "never", "havent", "hasnt", "didnt", "isnt", "arent", "nope",
            "without", "free", "nothing", "neither", "nor"}
HYPOTHETICAL = {"if", "know", "whether"}
LOOKBACK = 3  # words
# "if" makes the rest of its clause hypothetical, however far the sign is from it: "what should
# she do if she get severe headache" (Gemini set A).
CONDITIONAL = {"if"}

# Clauses are split before normalising, at punctuation and "but", so a negation never reaches
# across them: "no, i am bleeding" must still escalate.
CLAUSE = re.compile(r"[.,;:!?\n]+|\bbut\b", re.IGNORECASE)


def _cancelled(text: str, start: int, end: int, check_inside: bool) -> bool:
    words = text[:start].split()
    if any(w in NEGATORS or w in HYPOTHETICAL for w in words[-LOOKBACK:]):
        return True
    if any(w in CONDITIONAL for w in words):
        return True
    # Windowed patterns ("belly ... pain") can have the negation between their two ends:
    # "my belly is not paining me again".
    return check_inside and any(w in NEGATORS for w in text[start:end].split()[1:-1])


def _first(pattern, text, check_inside=False):
    """The first match not cancelled by a negation or hypothetical."""
    for m in pattern.finditer(text):
        if not _cancelled(text, m.start(), m.end(), check_inside):
            return m.group(0)
    return None


# --- detection --------------------------------------------------------------------------

def _detect_clause(t: str, whole: str) -> list[Finding]:
    """Signs reported in clause t. Words that qualify a sign (how severe, how weak) are looked
    for in the whole message: "fever, i cant leave my bed" is one report across two clauses."""
    found = []

    def add(sign, level, phrase):
        if phrase:
            found.append(Finding(sign, level, phrase))

    add("bleeding", URGENT, _first(BLEEDING, t))
    add("convulsions", URGENT, _first(CONVULSION, t))
    add("breathing", URGENT, _first(BREATHING, t) or _first(BREATHING_WINDOW, t, check_inside=True))

    vision = _first(VISION, t)
    headache = _first(HEADACHE, t)
    if vision:
        add("headache_vision", URGENT, vision)
    elif headache:
        severe = HEADACHE_SEVERE.search(whole)
        add("headache_vision" if severe else "feels_ill", URGENT if severe else SOON, headache)

    fever = _first(FEVER, t)
    if fever:
        weak = TOO_WEAK.search(whole)
        add("fever_weak" if weak else "fever", URGENT if weak else SOON, fever)

    pain = _first(BELLY_PAIN, t, check_inside=True)
    if pain:
        severe = SEVERE.search(whole)
        add("severe_pain" if severe else "abdominal_pain", URGENT if severe else SOON, pain)

    # The baby can be named in one clause and the change in the next: "the baby was kicking a
    # lot but today i feel nothing at all" (seen on both Gemini sets).
    if MOVE_NOUN.search(whole) and not MOVE_STILL_FINE.search(t):
        add("no_movement", URGENT, _first(MOVE_LESS, t))

    if not re.search(r"\bvein", t) and BODY_PART.search(t):
        add("swelling", SOON, _first(SWELLING, t))

    add("waters", SOON, _first(WATERS, t, check_inside=True))

    if not fever and not headache:
        add("feels_ill", SOON, _first(FEELS_ILL, t))
    return found


def detect(text: str) -> list[Finding]:
    """Every danger sign the message reports, with the phrase that triggered it."""
    found = []
    whole = normalise(text)
    for clause in CLAUSE.split(text):
        t = normalise(clause)
        if t:
            found.extend(_detect_clause(t, whole))
    return found


def triage(text: str) -> tuple[str, str | None]:
    """The most urgent level reported, and its sign (the first one found at that level)."""
    findings = detect(text)
    if not findings:
        return NONE, None
    best = max(findings, key=lambda f: RANK[f.level])
    return best.level, best.sign
