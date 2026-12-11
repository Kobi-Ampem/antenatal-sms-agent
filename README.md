# antenatal-sms-agent

An SMS assistant for pregnant women on feature phones. It answers common questions from short,
sourced answer cards, reminds women of their antenatal check-ups, and when a message describes a
danger sign it tells her to go to a health facility and alerts her midwife. The danger-sign check
is deterministic and runs before any language model.

> **Not a medical device, and not tested with real women.** Every message here is synthetic, the
> evaluation labels were written by the developer, and no clinician has reviewed the content. The
> point is the engineering: how to put a language model behind a safety layer you can measure.

![The simulator: a medicine question refused, then an urgent message escalated to the midwife](docs/img/simulator.png)

## Why

Many pregnant women in Ghana use feature phones and live far from a clinic. They miss antenatal
contacts and may not recognise danger signs. An SMS service can help, but one rule is absolute:
a woman who texts "I am bleeding" must be told to go now, and her midwife must know, every time.

## How it works

Every inbound SMS goes through the same fixed order:

1. **Commands**: `DUE 2027-03-15` or `JOIN 20` registers the pregnancy; `STOP` ends reminders.
2. **Danger-sign safety layer** (deterministic): rules written from the WHO danger-sign lists, with
   spelling variants, Ghanaian English and Pidgin, and negation ("no bleeding"). A hit sends a
   fixed reply in WHO's own words ("go to the hospital or health centre now, day or night, do not
   wait") and alerts the midwife. The model is never asked.
3. **Medicine guard**: questions about doses or whether a drug or herbal remedy is safe get a fixed
   refusal pointing to the midwife.
4. **Answers**: the best of 15 answer cards, each under two SMS and each citing its WHO source.
   The model (Gemini) may reword the card for her question; a validator rejects any reply with a
   number or medicine not in the card, any reassurance ("don't worry", "it's normal") or more than
   two SMS, and then the card itself is sent.
5. **Not understood**: a reply that still carries the danger-sign safety net.

Reminders follow WHO's eight-contact schedule (by 12 weeks, then 20, 26, 30, 34, 36, 38 and 40).

## Results

The test set (386 messages) was written and committed **before any rule existed** and is pinned
by its hash; it was run once ([decision 0003](docs/decisions/0003-freeze-the-test-set-before-writing-rules.md)).

| measure | keyword baseline | this system | target |
|---|---|---|---|
| danger recall (any danger sign flagged) | 71.0% | **99.0%** | 98% |
| urgent recall | 74.8% | **97.5%** | |
| false alarms on messages with no danger | 26.4% | **0.5%** | |
| false reassurance (danger message not escalated, end to end) | | **0** | 0 |
| medicine questions refused | | **30 / 30** | 100% |
| correct answer card for questions | | 92.9% | |

The two missed danger messages were written in Twi, which the rules do not cover (stated in the
labelling guide in advance).

**On text I did not write, the rules are weaker.** I wrote the test set myself, so I knew its
phrasings. Gemini then wrote two sets of 240 messages each (labelled by what it was asked to
write), and each was scored once before any change:

| measure | Gemini set A, before fixes | Gemini set B, fresh, after fixing from A |
|---|---|---|
| danger recall | 89.4% (keyword baseline 87.2%) | **93.3%** (keyword baseline 85.0%) |
| urgent recall | 79.0% | 85.7% |
| false alarms | 20.0% (baseline 70.0%) | 11.7% (baseline 71.7%) |
| danger messages answered with a card, not escalated | 9 / 180 | 5 / 180 |

The misses were mostly Pidgin ("she no feel the baby move", "she is fitting and foaming"). Every
gap found was then fixed and all four sets now sit in the regression gate at 0 false reassurance,
so **93.3% is the honest figure for unseen text**; the fixes after set B have not been measured
on a fresh set.

**Live model replies** (`gemini-3.1-flash-lite`, 115 questions): after one validator fix, every
answered reply passed the checks; 14 calls (12%) failed on the free tier and the card was sent
instead. A hand audit of 30 replies found none that added a fact, number, medicine or
reassurance beyond its card.

Every number and every error is listed in [`experiments/RESULTS.md`](experiments/RESULTS.md).

## What went wrong along the way

Every real bug and failed idea is in [`docs/LOG.md`](docs/LOG.md). The main ones:

- **"I don't understand" sounded like "wait".** Two danger messages in Twi were not understood and
  got "please ask your midwife at your next check-up". Detection will always miss something, so
  the reply for anything not understood now tells her which signs mean go now.
- **The test set found a gap the development set could not.** "High fever, can't get out of bed"
  was triaged only as "soon"; no development message used that wording. Fixed after the one
  held-out run, and the number before the fix is the one reported.
- **Splitting sentences broke severity.** Clause-scoped negation (so that "no, I am bleeding" still
  escalates) separated "fever" from "I can't leave my bed"; qualifiers are now read across the
  whole message, negation only within the clause.
- **A page reference in the sources was wrong**, found while reading the next sheet; corrected.
- **Rules tuned on my own phrasings.** 99% on my test set became 89% on Gemini's. The rules had
  never seen most Pidgin, and a sentence split at "but" hid "the baby was kicking but today
  nothing at all" on both Gemini sets.
- **The validator rejected good replies.** "tablets" counted as a new medicine when the card said
  "tablet"; a fake model that echoes the card could never have shown it.
- **The live check audited a different reply from the one it sent**: it called the model twice
  per question. Found by reading the code before the first real run.

## Run it

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest                                              # 168 tests, including the safety regression gate

python -m ancsms.evaluate --set test --classifier safety --show-misses
python -m ancsms.evaluate --set test --agent        # end to end: escalations, refusals, reassurance

uvicorn ancsms.app:app                              # simulator at http://127.0.0.1:8000/

export GEMINI_API_KEY=...                           # optional: real model replies
python -m ancsms.live_eval paraphrases --name gemini_c   # a new model-written test set
python -m ancsms.live_eval replies                  # validator pass rate and an audit sample
```

Without a key, a deterministic fake model is used and everything except the live evaluation runs.

## Layout

```
src/ancsms/      normalise, safety, scope, cards, validate, llm, agent, reminders, store, app, evaluate
cards/           the 15 answer cards (one file each, with source)
eval/            labelling guide, frozen test set, development set, Gemini sets A and B
docs/            sources with quotes, decisions, engineering log, screenshot
experiments/     RESULTS.md
```

## Sources

WHO, *Pregnancy, Childbirth, Postpartum and Newborn Care: a guide for essential practice*, 3rd
edition (sections C7, C14, C15 and sheet M2), and WHO, *Recommendations on antenatal care for a
positive pregnancy experience* (2016). Quotes and page numbers are in
[`docs/SOURCES.md`](docs/SOURCES.md).

## Limitations

- Synthetic messages, developer-written or model-written labels, no clinician review, no real
  users. Real women's messages would be different again from both.
- English, Ghanaian English and Pidgin only; Twi is not understood (the safety net still applies).
- Keyword card choice: about 1 in 14 questions gets a safe but unhelpful card.
- Only synthetic text is ever sent to the model; the free tier's data terms allow Google to use it.

## Licence

MIT
