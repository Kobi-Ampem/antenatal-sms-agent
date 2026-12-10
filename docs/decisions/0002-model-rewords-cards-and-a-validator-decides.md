# 0002: the model only rewords a card, and a validator decides what is sent

Date: 24 Nov 2026

## Context

Ordinary questions ("I vomit every morning") deserve a friendly reply in her own words. A model
writes that well, but it can also invent facts, numbers, medicine names or reassurance, and on a
free tier it will sometimes be unavailable.

## Options

1. **Let the model answer freely** from its general knowledge.
2. **Retrieval over documents** (the WHO guidelines) with the model writing from the passages.
3. **Short answer cards** written from the sources and checked by hand; keyword scoring picks one;
   the model may only reword it; a deterministic validator checks the result and sends the card
   itself if anything is wrong.

## Choice

Option 3.

## Why

- The content a woman can receive is fixed in advance: 15 cards, each under two SMS, each citing
  its WHO section, reviewable in an afternoon. The model changes the wording, never the facts.
- The validator is strict and cheap: GSM-7 and at most two SMS, no number or medicine name that
  is not in the card, no reassurance phrases. On any failure, or if the model is down, the card
  goes out unchanged, so a bad generation makes a reply less friendly, never less safe.
- Document retrieval would pull in clinical passages written for health workers (doses,
  procedures) and adds a moving part that is hard to check. This project is about safety
  layering, not retrieval.

## Trade-off accepted

Questions outside the 15 topics get "I did not understand", with the danger-sign safety net,
instead of an answer. Keyword card choice reached 92.9% on the test set; its mistakes give a
safe but unhelpful card ("is it good to drink lots of water" got the alcohol card).
