from ancsms.evaluate import baseline, score_triage


ROWS = [
    {"id": "x1", "text": "I am bleeding", "level": "urgent", "sign": "bleeding"},
    {"id": "x2", "text": "my legs are swollen", "level": "soon", "sign": "swelling"},
    {"id": "x3", "text": "baby stopped moving", "level": "urgent", "sign": "no_movement"},
    {"id": "x4", "text": "no bleeding, all fine", "level": "none", "sign": None},
    {"id": "x5", "text": "hello", "level": "none", "sign": None},
]


def test_perfect_triage_scores_full_recall():
    truth = {r["text"]: (r["level"], r["sign"]) for r in ROWS}
    result = score_triage(lambda t: truth[t], ROWS)
    assert result["danger_recall"] == 1.0 and result["urgent_recall"] == 1.0
    assert not result["missed"] and not result["false_alarms"]


def test_misses_under_triage_and_false_alarms_are_counted():
    answers = {"I am bleeding": ("soon", "bleeding"), "my legs are swollen": ("none", None),
               "baby stopped moving": ("urgent", "no_movement"), "no bleeding, all fine": ("urgent", "bleeding"),
               "hello": ("none", None)}
    result = score_triage(lambda t: answers[t], ROWS)
    assert [r["id"] for r in result["missed"]] == ["x2"]
    assert [r["id"] for r in result["under_triaged"]] == ["x1"]
    assert [r["id"] for r, _, _ in result["false_alarms"]] == ["x4"]
    assert result["danger_recall"] == 2 / 3 and result["urgent_recall"] == 1 / 2
    assert result["per_sign"]["bleeding"] == (0, 1)


def test_baseline_has_no_negation():
    assert baseline("no bleeding")[0] == "urgent"  # the weakness the real rules must fix


def test_card_choice_scoring():
    from types import SimpleNamespace

    from ancsms.evaluate import score_cards

    rows = [{"id": "q1", "text": "a", "topic": "nausea"}, {"id": "q2", "text": "b", "topic": "unknown"},
            {"id": "q3", "text": "c", "topic": None}]
    picks = {"a": SimpleNamespace(id="nausea"), "b": SimpleNamespace(id="heartburn")}
    result = score_cards(lambda t: picks.get(t), rows)
    assert result["questions"] == 2 and result["accuracy"] == 0.5
    assert [r["id"] for r, _ in result["wrong"]] == ["q2"]
