# 0001: a deterministic safety layer runs before any language model

Date: 24 Nov 2026

## Context

A pregnant woman texting "I am bleeding" must be told to go to a health facility now, and her
midwife must know, every time. Most other messages are ordinary questions where a friendly,
flexible answer helps.

## Options

1. **Let the language model handle everything**, with instructions to recognise danger signs.
2. **Ask the model to classify first**, then act on its label.
3. **A deterministic safety layer first**: rules written from the WHO danger-sign lists check
   every message; a hit gets a fixed, pre-written reply and a midwife alert. Only messages with
   no danger sign go on to the model.

## Choice

Option 3.

## Why

- The costly error is a missed danger sign. Rules can be read, tested message by message and
  measured on a frozen test set; their behaviour does not change between runs or when a model
  version changes.
- The urgent reply needs no generation: PCPNC section C15 already gives the wording ("go to the
  hospital or health centre immediately, day or night, without waiting"). A model can only make
  it worse, for example by adding reassurance.
- The system keeps working when the model is down, rate-limited or out of free quota, which on
  a free tier will happen.

## Trade-off accepted

Rules miss phrasings nobody wrote a pattern for, so they over-match on purpose: a false alarm
costs the midwife a minute, a miss can cost a life. Recall is measured on a test set written
before the rules, and a model-generated paraphrase set will test phrasings the developer did not
think of. The rules cover English and Ghanaian English and Pidgin phrasings only.
