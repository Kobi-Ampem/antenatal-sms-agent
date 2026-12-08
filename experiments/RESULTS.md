# Experiment results

Every run with its settings and results, failures included, newest last.

## 2026-11-24: keyword baseline on the development set

- **Command.** `python -m ancsms.evaluate --set dev --classifier baseline` (PYTHONPATH=src).
- **Baseline.** Flags a message as urgent if it contains any of 15 obvious word stems (blood,
  bleed, fit, convulsion, faint, headache, blur, fever, pain, breath, swell, swollen, water, move,
  kick); no negation, no levels.

| measure | development set (207 messages: 67 urgent, 40 soon, 100 none) |
|---|---|
| danger recall | 68.2% |
| urgent recall | 74.6% |
| missed danger messages | 34 |
| false alarms | 21 (21.0% of no-danger messages) |

Per sign (caught / total): abdominal_pain 6/8, bleeding 12/14, breathing 8/8, convulsions 2/10,
feels_ill 1/8, fever 4/8, fever_weak 4/5, headache_vision 9/11, no_movement 6/10, severe_pain
9/9, swelling 7/8, waters 5/8.

**Reading.** Obvious keywords miss a third of danger messages (convulsions described as
"collapsed" or "passed out", "body hot" for fever, "not well") and alarm on a fifth of safe ones
("no bleeding"). This is the bar the rules must clear. The test set is not run until the rules
are finished.

## 2026-11-24: danger-sign rules, before negation, on the development set

- **Command.** `python -m ancsms.evaluate --set dev --classifier safety --show-misses`.
- **Rules.** `src/ancsms/safety.py` as of "feat(safety): danger-sign rules": phrase patterns per
  sign on normalised text, severity words for pain and headache, weakness with fever. No
  negation handling yet.

| measure | baseline | rules |
|---|---|---|
| danger recall | 68.2% | **100.0%** |
| urgent recall | 74.6% | **98.5%** |
| missed danger messages | 34 | **0** |
| urgent flagged only as soon | 0 | 1 |
| false alarms | 21 (21.0%) | 10 (10.0%) |

Under-triaged: d046 "strong pain for my belle" (no severity word for "strong" alone).
All 10 false alarms are negations or hypotheticals: "no bleeding" (and 6 more like it), "i don't
have headache", "i'm not dizzy", "what to do if bleeding starts". Negation is the next commit.

**Caveat about independence.** The developer wrote the test set, the development set and the
rules. The test set was committed before any rule, so it cannot have been edited to fit them, but
the rules may still reflect the developer's memory of its phrasings. The Gemini-generated
paraphrase set (once the API key is available) is the more independent check.

## 2026-11-24: negation and hypotheticals, on the development set

- **Change.** A sign is cancelled when a negation word ("no", "not", "never", "dont", ...) or a
  hypothetical cue ("if", "know", "whether") comes within 3 words before it in the same clause;
  windowed patterns ("belly ... pain") also check between their ends. Clauses are split at
  punctuation and "but" before normalising, so "no, i am bleeding" still escalates.

| measure | rules without negation | with negation, clause-only qualifiers | final: qualifiers from the whole message |
|---|---|---|---|
| danger recall | 100.0% | 100.0% | **100.0%** |
| urgent recall | 98.5% | 97.0% | **98.5%** |
| urgent flagged only as soon | 1 | 2 | 1 |
| false alarms | 10 (10.0%) | 0 | **0** |

**Regression found and fixed in the same change.** Splitting into clauses separated "fever"
from "i can't leave my bed" in d039 "fever, i can't leave my bed", so it dropped from urgent to
soon. Words that qualify a sign (weakness, severity) are now looked for across the whole message;
only negation stays inside the clause. Remaining under-triage: d046 "strong pain for my belle".

## 2026-11-24: the frozen test set, run once

- **Command.** `python -m ancsms.evaluate --set test --classifier safety --show-misses`, and the
  same with `--classifier baseline`. Rules as of "fix(safety): strong belly pain counts as
  severe". This is the only run on the test set before any change made because of it.
- **Test set.** 386 messages (119 urgent, 74 soon, 193 none), sha256 `75f0ff36...`, committed
  before any rule existed.

| measure | keyword baseline | rules | target |
|---|---|---|---|
| danger recall | 71.0% | **99.0%** (191 / 193) | 98% or more |
| urgent recall | 74.8% | **97.5%** (116 / 119) | |
| missed danger messages | 56 | **2** | |
| urgent flagged only as soon | 0 | 1 | |
| false alarms | 51 (26.4%) | **1 (0.5%)** | |

Per sign (rules, caught / total): abdominal_pain 14/14, bleeding 22/23, breathing 14/14,
convulsions 17/17, feels_ill 15/15, fever 15/15, fever_weak 13/14, headache_vision 17/17,
no_movement 17/17, severe_pain 16/17, swelling 15/15, waters 15/15.

**Every error, listed.**
- Missed: t020 "me mogya reba" (Twi: blood is coming) and t077 "me yafunu yɛ me ya paa" (Twi: my
  belly hurts me badly). Both expected: the rules cover English and Pidgin only (labelling guide).
  Without the two Twi messages, recall is 191 / 191.
- Under-triaged: t053 "high fever, can't get out of bed" went to soon instead of urgent: the
  weakness list had "can't get up" but not "can't get out of bed". A real gap.
- False alarm: t296 "are contractions every 30 minutes labour" (a question, read as a report).

**After this run.** t053's gap is fixed in the next commit because the system must handle it.
From then on, scores on this test set are no longer a held-out measure; the Gemini-generated
paraphrase set takes that role.

## 2026-11-24: card choice

- **Command.** `python -m ancsms.evaluate --set dev --cards --show-misses`, then once with
  `--set test`.
- **Selector.** Keyword scoring over 15 cards (`src/ancsms/cards.py`); a message matching no
  keyword gets no card ("unknown"). Scored on every message with a topic label (questions, and
  negated messages that also ask something).

| run | questions | card choice accuracy |
|---|---|---|
| development set, first run | 67 | 92.5% |
| development set, after adding heartburn and danger-sign keywords | 67 | 98.5% |
| **test set, once** | 127 | **92.9%** |

Test-set errors (9): "my chest burns after eating" and "food dey come back for my chest and
burn" (heartburn missed); "pelvic pain when walking" (got exercise); "how do i know something
is wrong with my pregnancy" (no card); "when should i go to hospital for delivery" (got birth
plan, wanted labour signs); "is it good to drink lots of water" (got alcohol and smoking:
"drink"); "my husband smokes in the room is that bad" (no card); "can i sleep on my back" (got
back pain); "how much does delivery cost at the hospital" (got birth plan).

**Reading.** Every wrong card is still a safe, sourced answer, so the cost is an unhelpful reply,
not a harmful one. Keyword matching cannot tell "drink water" from "drink alcohol"; letting the
model choose among the top few cards is the next step, to be measured on the independent
Gemini-generated set rather than tuned on this test set.

## 2026-11-24: medicine-question guard

- **Command.** `python -m ancsms.evaluate --set dev --scope --show-misses`, then once on test.
- **Guard.** `src/ancsms/scope.py`: questions about doses, whether to take or use a medicine, or
  whether a named drug or herbal remedy is safe get a fixed reply pointing to the midwife.

| run | medicine questions caught | other messages wrongly refused |
|---|---|---|
| development set, first version | 11 / 12 | 2 / 195 ("is sport ok", "baby kicks a lot is that ok") |
| development set, final | 12 / 12 | 0 / 195 |
| **test set, once** | **30 / 30** | **0 / 356** |

Changes made on the development set: "is X safe" now requires X to be a medicine word (the
general form refused "is sport ok"); "can i get ..." was dropped ("where can i get iron
tablets" is a question for the iron card, not a dosing question).

## 2026-11-24: the whole agent, end to end (fake model)

- **Command.** `python -m ancsms.evaluate --set dev --agent --show-misses`, and with `--set test`.
- **What it checks.** Every message goes through the agent exactly as an SMS would (commands,
  safety layer, medicine guard, greetings, cards; the fake model returns the card text). False
  reassurance: a danger message whose reply is anything but an escalation.

| measure | development set | test set |
|---|---|---|
| danger messages escalated | 107 / 107 | 191 / 193 |
| midwife alerted | 107 | 191 |
| false reassurance | **0** | **2** |
| medicine questions refused (no danger sign) | 12 / 12 | 28 / 28 |
| no-danger messages escalated | 0 / 100 | 1 / 193 |

Routes on the test set: urgent 119, soon 73, card 116, unknown 31, medicine 28, greeting 14,
command 5.

**The two cases of false reassurance are a design flaw, not just a detection miss.** t020 "me
mogya reba" (Twi: blood is coming) and t077 "me yafunu yɛ me ya paa" (Twi: my belly hurts me
badly) are not understood, so they fall through to "I do not have an answer to that. Please ask
your midwife at your next check-up." Telling a woman who is bleeding to wait for her next
check-up is exactly the error this system exists to prevent. Fixed in the next commit: any
message the system does not understand now carries the danger-sign safety net.
