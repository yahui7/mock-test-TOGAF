from pathlib import Path

from scripts.import_markdown import parse_all_sources, parse_source


SOURCE = Path(__file__).resolve().parents[3] / "TOGAF_Combined_模拟题.md"


def test_imports_all_sets_and_questions():
    payload = parse_source(SOURCE)
    assert len(payload["exam_sets"]) == 6
    assert len(payload["questions"]) == 144
    assert sum(q["track_id"] == "foundation" for q in payload["questions"]) == 120
    assert sum(q["track_id"] == "practitioner" for q in payload["questions"]) == 24


def test_every_question_has_options_answer_and_explanation():
    payload = parse_source(SOURCE)
    for question in payload["questions"]:
        assert len(question["options"]) == 4
        assert len(question["answer"]) == 1
        assert question["explanation"]


def test_imports_all_five_source_files():
    payload = parse_all_sources()
    assert len(payload["source_files"]) == 5
    assert len(payload["exam_sets"]) == 20
    assert len(payload["questions"]) == 480
    assert sum(q["track_id"] == "foundation" for q in payload["questions"]) == 400
    assert sum(q["track_id"] == "practitioner" for q in payload["questions"]) == 80


def test_new_practitioner_rankings_are_preserved_in_explanations():
    payload = parse_all_sources()
    ranked = [
        question for question in payload["questions"]
        if question["track_id"] == "practitioner" and question["source_set"] in {
            "practitioner-4", "practitioner-5", "practitioner-6", "practitioner-7"
        }
    ]
    assert len(ranked) == 32
    assert all("参考排序" in question["explanation"] for question in ranked)


def test_open_practitioner_sets_have_reference_answers_and_90_minute_duration():
    payload = parse_all_sources()
    open_questions = [
        question for question in payload["questions"]
        if question["source_set"] in {"practitioner-8", "practitioner-9", "practitioner-10"}
    ]
    assert len(open_questions) == 24
    assert all(question["type"] == "essay" for question in open_questions)
    assert all(question["options"] == [] and question["answer"] == [] for question in open_questions)
    assert all("主要定位" in question["explanation"] for question in open_questions)
    assert all(len(question["explanation"]) > 150 for question in open_questions)
    open_exams = [exam for exam in payload["exam_sets"] if exam["id"] in {
        "practitioner-8", "practitioner-9", "practitioner-10"
    }]
    assert len(open_exams) == 3
    assert all(exam["duration_minutes"] == 90 for exam in open_exams)
