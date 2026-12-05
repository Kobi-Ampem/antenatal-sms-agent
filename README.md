# antenatal-sms-agent

An SMS assistant for pregnant women on feature phones. It answers common questions from short,
sourced answer cards, reminds women of their antenatal care contacts, and when a message
describes a danger sign it tells the woman to go to a health facility and alerts her midwife.
The danger-sign check is deterministic and runs before any language model.

Status: in progress. Not a medical device; see the limits below once written.

## Setup

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
```
