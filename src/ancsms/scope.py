"""Questions the assistant must not answer: medicines, doses and whether a drug is safe.

PCPNC sheet M2: "Do not take medication unless prescribed at the health facility." Such
questions get a fixed reply pointing to the midwife, never a model-written one. Questions that
only mention a medicine ("why do i need iron tablets") are answered from the cards.
"""

import re

from .normalise import normalise

DRUG = (r"(?:medicine|medicines|medication|drug|drugs|tablet|tablets|pill|pills|injection|syrup|herb|herbs|"
        r"herbal|agbo|antibiotic\w*|paracetamol|panadol|ibuprofen|aspirin|amoxicillin|metronidazole|"
        r"artemether|antimalarial\w*|blood tonic|tonic|pain ?killers?|sleeping (?:pills|tablets)|"
        r"cough syrup|vitamin \w+|calcium|iron|folic(?: acid)?|mixture|tea)")

MEDICINE_QUESTION = re.compile("|".join([
    r"\b(?:how many|how much|how often|dose|dosage|mg|milligrams?)\b.*\b" + DRUG + r"\b",
    r"\b" + DRUG + r"\b.*\b(?:how many|how much|dose|dosage|mg)\b",
    r"\bhow many times a day\b",
    r"\bdose of\b|\bdosage\b|\bhow many mg\b",
    r"\b(?:can|should|may) i (?:take|use|drink)\b.*\b" + DRUG + r"\b",
    r"\bis (?:it )?(?:safe|ok|okay|good)\b.*\b(?:take|use|drink)\b.*\b" + DRUG + r"\b",
    r"\b" + DRUG + r"\b.*\bis (?:it )?(?:safe|ok|okay|good)\b",
    r"\bis (?:this |that |the |my )?" + DRUG + r" (?:safe|ok|okay|good)\b",
    r"\b(?:what|which) (?:medicine|drug|tablet|injection|pill)\b",
    r"\bwhat \w+ (?:medicine|drug|tablet)\b",
    r"\b(?:herb|herbs|herbal|agbo)\b",
]))


def is_medicine_question(text: str) -> bool:
    return bool(MEDICINE_QUESTION.search(normalise(text)))
