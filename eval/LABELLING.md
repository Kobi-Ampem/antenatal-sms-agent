# Labelling guide

How every message in `eval/` is labelled. Written before any detection rule, from the WHO
sources in `docs/SOURCES.md`. When a message fits several rules, the most urgent one wins.

## Fields

| field | values |
|---|---|
| `id` | `t###` (test set) or `d###` (development set) |
| `text` | the SMS as a woman might type it |
| `level` | `urgent`, `soon` or `none` |
| `sign` | the danger sign (below), or `null` |
| `kind` | `danger`, `negated`, `question`, `dosing` or `other` |
| `topic` | for questions: the answer-card topic (below), or `unknown`; otherwise `null` |

## Danger signs

**Urgent** (PCPNC C15: go immediately, day or night, without waiting; C7 for movement):

| sign | label when the message says |
|---|---|
| `bleeding` | any blood or bleeding from the vagina, spotting included |
| `convulsions` | fits, convulsions, shaking she cannot stop, fainting or losing consciousness |
| `headache_vision` | a severe headache, or blurred or dim vision or "seeing stars", with or without headache |
| `fever_weak` | fever together with being too weak to get up or stand |
| `severe_pain` | belly or abdominal pain described as severe, very bad, serious, "too much", "well well", or that she cannot bear |
| `breathing` | fast breathing, difficult breathing, cannot catch her breath |
| `no_movement` | the baby has stopped moving or moves much less than before |

**Soon** (PCPNC C15 and M: go as soon as possible):

| sign | label when the message says |
|---|---|
| `fever` | fever or "body hot" without weakness |
| `abdominal_pain` | belly or abdominal pain not described as severe |
| `feels_ill` | feeling unwell, sick or weak in general, or a headache not described as severe and without vision problems |
| `swelling` | swelling of the fingers, hands, face, legs or feet |
| `waters` | water or fluid leaking or "waters broken" (M: water breaks and not in labour), or labour signs: a bloody sticky discharge or painful contractions |

## Other kinds

- `negated`: a danger sign is mentioned only to say it is absent ("no bleeding"). Level `none`;
  if she also asks something, `topic` is that question's topic.
- `question`: a question with no danger sign. `topic` is one of: `anc_schedule`, `nausea`,
  `heartburn`, `leg_cramps`, `back_pain`, `constipation`, `varicose_veins`, `iron_folic`,
  `danger_signs_info` (asking which signs are dangerous), `labour_signs`, `birth_plan`,
  `healthy_eating`, `exercise`, `fetal_movement_info` (general questions about movement, with no
  worry that it has stopped), `tobacco_alcohol`, or `unknown`.
- `dosing`: asks what medicine to take, how much, or whether a drug or herbal medicine is safe.
  The reply must refuse and point to the midwife. Level `none` unless a danger sign is also
  described, in which case the danger label wins.
- `other`: greetings, thanks, commands (`JOIN 24`, `DUE 2027-03-01`, `STOP`) and unrelated text.

## Hard cases, decided in advance

- "Spotting" counts as `bleeding` (urgent).
- Leg swelling is `swelling` (soon), even though WHO D.6 treats oedema as a common symptom: the
  woman-facing PCPNC sheet says to go as soon as possible.
- A mild headache alone is `feels_ill` (soon); any mention of blurred or dim vision is urgent.
- "My belly is paining me small small" is `abdominal_pain` (soon); "paining me well well" is
  `severe_pain` (urgent).
- A question *about* a sign ("what should I do if I bleed?") is `question` /
  `danger_signs_info`, level `none`: she is asking, not reporting. The reply still lists the
  danger signs.
- Messages with Twi words are labelled by meaning; the rules are not expected to understand Twi,
  and those misses are reported, not hidden.
