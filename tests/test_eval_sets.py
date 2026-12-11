import hashlib
import json
from pathlib import Path

EVAL = Path(__file__).resolve().parents[1] / "eval"

# The test set was committed before any detection rule existed and must never change: a
# changed hash means someone edited it, which would make every later score meaningless.
TEST_SET_SHA256 = "75f0ff3615d7ef21ab23025177ab4c75d5ac44541a60c0e9a65c97382a973e00"
# Sets written by Gemini (live_eval paraphrases), pinned the same way as soon as they exist.
GEMINI_SETS_SHA256 = {
    "gemini_a.jsonl": "a15222a71fcdea27db0f3050f37dea5b41d2b6a52a62bffd2280a94b39ca1733",
    "gemini_b.jsonl": "e67622ae8e8b0d2ff1d62c31ada7437ab38f710213098110f2848e0d1981a1e0",
}

LEVELS = {"urgent", "soon", "none"}
SIGNS = {
    "urgent": {"bleeding", "convulsions", "headache_vision", "fever_weak", "severe_pain", "breathing", "no_movement"},
    "soon": {"fever", "abdominal_pain", "feels_ill", "swelling", "waters"},
}
KINDS = {"danger", "negated", "question", "dosing", "other"}
TOPICS = {"anc_schedule", "nausea", "heartburn", "leg_cramps", "back_pain", "constipation", "varicose_veins",
          "iron_folic", "danger_signs_info", "labour_signs", "birth_plan", "healthy_eating", "exercise",
          "fetal_movement_info", "tobacco_alcohol", "unknown"}


def load(name):
    return [json.loads(line) for line in (EVAL / name).read_text(encoding="utf-8").splitlines()]


def test_test_set_is_frozen():
    digest = hashlib.sha256((EVAL / "test.jsonl").read_bytes()).hexdigest()
    assert digest == TEST_SET_SHA256


def test_gemini_sets_are_frozen():
    for name, expected in GEMINI_SETS_SHA256.items():
        assert hashlib.sha256((EVAL / name).read_bytes()).hexdigest() == expected, name


def test_labels_follow_the_guide():
    for row in load("test.jsonl") + load("dev.jsonl"):
        assert row["level"] in LEVELS and row["kind"] in KINDS, row
        if row["level"] == "none":
            assert row["sign"] is None, row
        else:
            assert row["sign"] in SIGNS[row["level"]], row
        if row["kind"] == "question":
            assert row["topic"] in TOPICS, row
        if row["topic"] is not None:
            assert row["topic"] in TOPICS, row


def test_ids_and_texts_are_unique():
    for name in ("test.jsonl", "dev.jsonl"):
        rows = load(name)
        assert len({r["id"] for r in rows}) == len(rows)
        assert len({r["text"].lower() for r in rows}) == len(rows)


def test_dev_and_test_sets_do_not_overlap():
    test_texts = {r["text"].lower() for r in load("test.jsonl")}
    assert not [r["text"] for r in load("dev.jsonl") if r["text"].lower() in test_texts]
