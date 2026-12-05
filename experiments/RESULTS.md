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
