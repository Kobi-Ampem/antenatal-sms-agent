# 0003: write and freeze the test set before writing any rule

Date: 24 Nov 2026

## Context

The safety layer's quality is only as believable as the messages it is measured on, and all of
them are synthetic, written by the same developer who writes the rules.

## Options

1. Write messages and rules together, and report the score on everything.
2. A development set for building the rules, and a test set written first, committed before any
   rule, pinned by its SHA-256 hash, and run once.
3. As 2, plus a third set written by a language model from descriptions of each sign, labelled by
   what was requested.

## Choice

Option 3, with the model-written set waiting for the API key.

## Why

- The git history proves the test set existed before the rules (it is commit 4; the rules come
  in commit 8), and a test fails if a single byte of it changes, so it cannot be edited to fit.
- Running it once gives one honest number (99.0% danger recall). When it found a gap that had to
  be fixed (fever with "can't get out of bed"), the fix went in, the result before the fix stayed
  in the results, and the set became a regression gate instead of a score.
- The developer still knows the test set's phrasings, which can leak into the rules. A
  model-written set is the more independent check, and it is reported separately.

## Trade-off accepted

None of these is real women's messages, and no clinician has reviewed the labels. The README
says so first, before any number.
