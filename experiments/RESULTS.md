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
