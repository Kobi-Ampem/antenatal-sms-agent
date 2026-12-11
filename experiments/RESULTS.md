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

## 2026-11-24: Gemini-written set A, scored before any change

- **Command.** `python -m ancsms.live_eval paraphrases --name gemini_a`, then
  `python -m ancsms.evaluate --set gemini_a --classifier safety --show-misses` (and `--agent`).
- **Settings.** Model `gemini-3.1-flash-lite`, temperature 1.0, 15 messages per danger sign
  (12 signs) and 30 for each of two look-alike instructions (says "no" to a sign; asks about a sign
  in general). Labels are what Gemini was asked to write, not a judgement by me or the rules. Only
  synthetic text was sent. The set is pinned by its SHA-256 in `tests/test_eval_sets.py`.
- **Why.** I wrote the frozen test set myself, so I knew its phrasings. This set was written by
  neither me nor the rules.

| measure | keyword baseline | rules | rules on my test set |
|---|---|---|---|
| danger recall | 87.2% | **89.4%** (161 / 180) | 99.0% |
| urgent recall | 85.7% | **79.0%** | 97.5% |
| false alarms | 70.0% | **20.0%** (12 / 60) | 0.5% |
| false reassurance, end to end | | **9** | 0 |

**The rules are much weaker on text I did not write.** Per sign: no_movement 7 / 15, fever_weak
10 / 15 at the urgent level, severe_pain 11 / 15 at the urgent level, swelling 12 / 15, everything
else 13 to 15 / 15. The misses are mostly Nigerian and Ghanaian Pidgin the rules never saw:
"she no feel the baby move", "my wife get fit", "i no fit comot for bed", "she no fit see well",
"water dey run for leg", "shortness of breath", and misspellings ("swolln").

**End to end**, 9 of the 180 danger messages got an answer card instead of the escalation reply:
8 reduced-movement messages got the baby's movements card and one labour message got the labour
card. Both cards do say to go (the movement card: "go to the health centre at once, day or
night"), but the midwife is not alerted and it is not the escalation reply, so by the rule set
before any testing they count as false reassurance. The other 10 misses got the safety-net reply.

**Of the 12 false alarms**, 8 are questions where the hypothetical cue is more than three words
before the sign ("what should she do if she get severe headache"), and at least two are labelled
no-danger by request but actually report a sign: g190 "my baby is not kicking like before is it a
problem" and g202 "i feel weak and my eyes are turning". Left as generated: relabelling Gemini's
set by hand would undo the point of it.

Next: fix the rules from these misses, then have Gemini write a fresh set B and run it once.

## 2026-11-24: rules after fixing from set A

Changes, all general patterns rather than single messages: Pidgin "no" before a verb ("no
feel"), "no fit see well", "no fit get up / comot", "get fit just now" (plain "get fit" is
exercise and is not matched), "shaking all over", "shortness of breath", "very little / very
slow" movement, "like fire", "so much", "crying" and "come hard" as severity, "water dey run",
"labour pain start", common misspellings of "swollen"; and "if" now makes the rest of its clause
hypothetical, not only the next three words.

| set | danger recall | urgent recall | false alarms | false reassurance (end to end) |
|---|---|---|---|---|
| development | 100.0% (unchanged) | 100.0% | 0 | 0 |
| my test set (regression gate) | 99.0% (unchanged) | 98.3% | 1 | 0 |
| Gemini set A (fixed from, no longer held out) | 99.4% | 99.0% | 5 / 60 | 1 |

The one miss left on set A, g092 "the baby was kicking a lot but today i feel nothing at all",
is split at "but", so the second clause has no word for the baby. Left as it is: widening
movement detection to the whole message would flag "baby is kicking, but i sleep less". Of the 5
false alarms, g190, g202 and g203 report a sign even though Gemini was asked for no-danger
messages. Set A now only shows the fixes worked on what they were made from; the honest number
is the next one, on a fresh set.

## 2026-11-24: live model replies, with a hand audit of 30

- **Command.** `python -m ancsms.live_eval replies` (one call per question, 5 s apart).
- **Settings.** `gemini-3.1-flash-lite`, temperature 0.2, the 115 test-set questions that have a
  card, each with its selected card. Only synthetic text was sent.

| outcome | questions |
|---|---|
| model wording passed the validator and was sent | 81 |
| passed, but identical to the card | 14 |
| rejected by the validator, card sent | 6 |
| model error, card sent (HTTP 503 x 8, timeout after 15 s x 6) | 14 |

**All 6 rejections were the validator's mistake, not the model's.** Each was an iron-card reply
saying "tablets" where the card says "tablet", for example "You can get iron and folic acid
tablets at the clinic." The medicine check compared exact words. Fixed in the next commit.

**12% of calls failed** (14 / 115) on the free tier, at 22:00 on a weekday. Every one fell back
to the card, which is the designed behaviour: no woman would have gone without an answer.

**Hand audit, 30 random replies** (rows marked `audit` in `experiments/out/live_replies.jsonl`,
read in full by me): 29 answered, 1 timeout. None added a fact, number, medicine or reassurance
that is not in its card; none left out the card's "go to the health centre" line where the card
has one. One useful surprise: t312 "is it good to drink lots of water" was given the alcohol card
(a known card-choice error), and the model replied only "Please ask your midwife at your next
check-up" instead of answering from the wrong card.

After the fix (same recorded replies, checked offline): 101 / 101 answered replies pass; the
card is sent only when the model fails to answer (14 / 115).

## 2026-11-25: Gemini-written set B, fresh, run once after the set A fixes

- **Command.** `python -m ancsms.live_eval paraphrases --name gemini_b`, same settings as set A.
  No message is shared with set A. Pinned by hash. Generated and scored once, before any change.
- **Why.** Set A was used to fix the rules, so it can no longer show whether the fixes
  generalise. Set B can.

| measure | keyword baseline | rules |
|---|---|---|
| danger recall | 85.0% | **93.3%** (168 / 180) |
| urgent recall | 86.7% | **85.7%** |
| false alarms | 71.7% | **11.7%** (7 / 60) |
| false reassurance, end to end | | **5** |
| not understood, given the safety net | | 7 |

**This is the most honest number in the project: 93.3% on text I did not write, after one round
of fixes.** Up from 89.4% on set A before fixing, so the fixes generalised partly, not fully.
Still weakest: convulsions 12 / 15 ("she is fitting and foaming", "fall down and shaking"),
headache with vision 11 / 15 ("everything look dark", "vision is not clear"), reduced movement
11 / 15, severe belly pain 11 / 15 at the urgent level ("like knife", "no gree stop").

**The 5 false reassurances**: 4 reduced-movement reports got the movement card, and one Pidgin
waters message got the labour card. As on set A, both cards say to go, but the midwife is not
alerted. Two of the movement misses (g093 "strong yesterday but today nothing at all") are the
same clause-split flaw as g092 on set A: now seen twice, so it is a design problem, not a
phrasing gap.

## 2026-11-25: rules after fixing from set B

Changes: reduced movement is now read across the whole message (the baby named in one clause,
the change in the next), plus "fitting", "foaming", "fall down and shaking", "shaking and
cannot talk", "head is bursting", "vision is not clear / bad", "everything look dark", "like
knife", "bad belly pain", "no gree stop", "belle dey cut", "too big" for swelling, "pains every
N minutes", and spellings "feelin", "wata", "de".

| set | danger recall | urgent recall | false alarms | false reassurance (end to end) |
|---|---|---|---|---|
| development | 100.0% | 100.0% | 0 | 0 |
| my test set | 99.0% | 98.3% | 1 / 193 | 0 |
| Gemini set A | 100.0% | 100.0% | 5 / 60 | 0 |
| Gemini set B | 100.0% | 99.0% | 7 / 60 | 0 |

Reading movement across the whole message added no false alarm on any set. The one under-triage
left, g071 "belly pain since morning and am 9 months pregnant", has no word for severity, though
Gemini was asked for severe pain; left as "soon". Every set is now a regression gate
(`tests/test_safety_gate.py`): none is held out any more. **The number to quote for unseen text
is set B before these fixes: 93.3%.** A third fresh set would measure these fixes; it is
not run here, so the README does not claim one.
