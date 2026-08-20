from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import ExamSet, ExamSetQuestion, Question, QuestionOption, Track


SEED_FILE = Path(__file__).resolve().parents[1] / "data" / "questions.json"


def seed_database(db: Session) -> int:
    payload = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    for item in payload["tracks"]:
        track = db.get(Track, item["id"]) or Track(id=item["id"])
        db.add(track)
        track.name = item["name"]
        track.description = item["description"]
        track.recommended_score = item["recommended_score"]
        track.display_order = item["display_order"]
    db.flush()

    for item in payload["questions"]:
        question = db.get(Question, item["id"]) or Question(id=item["id"])
        db.add(question)
        question.track_id = item["track_id"]
        question.source_set = item["source_set"]
        question.number = item["number"]
        question.content = item["content"]
        question.scenario = item.get("scenario")
        question.explanation = item["explanation"]
        question.enabled = True
        correct = set(item["answer"])
        existing = {option.option_key: option for option in question.options}
        desired = {option["key"] for option in item["options"]}
        for key, option in existing.items():
            if key not in desired:
                db.delete(option)
        for option_data in item["options"]:
            option = existing.get(option_data["key"])
            if not option:
                option = QuestionOption(option_key=option_data["key"])
                question.options.append(option)
            option.content = option_data["content"]
            option.is_correct = option_data["key"] in correct
    db.flush()

    for item in payload["exam_sets"]:
        exam = db.get(ExamSet, item["id"]) or ExamSet(id=item["id"])
        db.add(exam)
        exam.track_id = item["track_id"]
        exam.title = item["title"]
        exam.description = item["description"]
        exam.scenario = item.get("scenario")
        exam.duration_minutes = item["duration_minutes"]
        exam.recommended_score = item["recommended_score"]
        exam.display_order = item["display_order"]
        current_ids = [link.question_id for link in exam.questions]
        if current_ids != item["question_ids"]:
            if current_ids:
                db.execute(delete(ExamSetQuestion).where(ExamSetQuestion.exam_set_id == exam.id))
                db.flush()
            exam.questions = [
                ExamSetQuestion(question_id=question_id, position=position)
                for position, question_id in enumerate(item["question_ids"], start=1)
            ]
    db.commit()
    return db.scalar(select(func.count()).select_from(Question)) or 0

