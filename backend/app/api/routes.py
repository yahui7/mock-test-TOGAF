from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.database import get_db
from app.models import (
    Bookmark,
    ExamAnswer,
    ExamAttempt,
    ExamSet,
    ExamSetQuestion,
    PracticeAnswer,
    Question,
    QuestionOption,
    QuestionProgress,
    Track,
)
from app.schemas.api import (
    BookmarkRequest,
    ExamAnswerRequest,
    ExamAttemptCreateRequest,
    ExamSubmitRequest,
    PracticeAnswerRequest,
    ProgressUpdateRequest,
)
from app.services.scoring import correct_options, is_correct, normalize_options, update_progress


router = APIRouter(prefix="/api")


def question_options():
    return (
        selectinload(Question.options),
        selectinload(Question.track),
        selectinload(Question.progress),
        selectinload(Question.bookmark),
    )


def get_question_or_404(db: Session, question_id: str) -> Question:
    question = db.scalar(
        select(Question).where(Question.id == question_id, Question.enabled.is_(True)).options(*question_options())
    )
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    return question


def get_or_create_progress(db: Session, question_id: str) -> QuestionProgress:
    progress = db.get(QuestionProgress, question_id)
    if not progress:
        progress = QuestionProgress(question_id=question_id)
        db.add(progress)
        db.flush()
    return progress


def serialize_question(question: Question, include_answer: bool = False) -> dict:
    result = {
        "id": question.id,
        "type": "essay" if not question.options else "single",
        "track_id": question.track_id,
        "track_name": question.track.name,
        "source_set": question.source_set,
        "number": question.number,
        "content": question.content,
        "scenario": question.scenario,
        "options": [{"key": option.option_key, "content": option.content} for option in question.options],
        "progress": {
            "attempts": question.progress.attempts if question.progress else 0,
            "correct_count": question.progress.correct_count if question.progress else 0,
            "wrong_count": question.progress.wrong_count if question.progress else 0,
            "mastery": question.progress.mastery if question.progress else "unknown",
        },
        "bookmarked": question.bookmark is not None,
    }
    if include_answer:
        result.update(answer=correct_options(question), explanation=question.explanation)
    return result


@router.get("/health", include_in_schema=False)
def api_health() -> dict:
    return {"status": "ok"}


@router.get("/tracks")
def list_tracks(db: Session = Depends(get_db)) -> list[dict]:
    tracks = db.scalars(select(Track).order_by(Track.display_order)).all()
    result = []
    for track in tracks:
        total = db.scalar(select(func.count()).select_from(Question).where(Question.track_id == track.id, Question.enabled.is_(True))) or 0
        attempted = db.scalar(select(func.count()).select_from(QuestionProgress).join(Question).where(Question.track_id == track.id, QuestionProgress.attempts > 0)) or 0
        correct = db.scalar(select(func.sum(QuestionProgress.correct_count)).select_from(QuestionProgress).join(Question).where(Question.track_id == track.id)) or 0
        evaluated = db.scalar(select(func.sum(QuestionProgress.correct_count + QuestionProgress.wrong_count)).select_from(QuestionProgress).join(Question).where(Question.track_id == track.id)) or 0
        result.append({
            "id": track.id, "name": track.name, "description": track.description,
            "recommended_score": track.recommended_score, "question_count": total,
            "attempted_count": attempted, "accuracy": round(correct / evaluated * 100, 1) if evaluated else 0,
        })
    return result


@router.get("/questions")
def list_questions(
    track_id: str | None = None,
    source_set: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=0, ge=0, le=500),
    shuffle: bool = False,
    db: Session = Depends(get_db),
) -> list[dict]:
    statement = select(Question).where(Question.enabled.is_(True)).options(*question_options())
    if track_id:
        statement = statement.where(Question.track_id == track_id)
    if source_set:
        statement = statement.where(Question.source_set == source_set)
    if status_filter == "wrong":
        statement = statement.join(QuestionProgress).where(QuestionProgress.wrong_count > 0)
    elif status_filter == "unseen":
        statement = statement.outerjoin(QuestionProgress).where((QuestionProgress.question_id.is_(None)) | (QuestionProgress.attempts == 0))
    elif status_filter == "bookmarked":
        statement = statement.join(Bookmark, Bookmark.question_id == Question.id)
    elif status_filter in {"weak", "uncertain", "mastered"}:
        statement = statement.join(QuestionProgress).where(QuestionProgress.mastery == status_filter)
    questions = list(db.scalars(statement.order_by(Question.track_id, Question.source_set, Question.number)).unique().all())
    if shuffle:
        random.shuffle(questions)
    if limit:
        questions = questions[:limit]
    return [serialize_question(question) for question in questions]


@router.post("/practice/answer")
def submit_practice_answer(payload: PracticeAnswerRequest, db: Session = Depends(get_db)) -> dict:
    question = get_question_or_404(db, payload.question_id)
    selected = normalize_options(payload.selected_options)
    if not question.options:
        if selected:
            raise HTTPException(status_code=422, detail="开放式情景题无需选择答案")
        progress = get_or_create_progress(db, question.id)
        progress.attempts += 1
        progress.last_answer = "[]"
        progress.last_answered_at = datetime.now(timezone.utc)
        db.commit()
        return {
            "correct": None,
            "selected_options": [],
            "correct_options": [],
            "explanation": question.explanation,
        }
    if not selected:
        raise HTTPException(status_code=422, detail="请选择一个答案")
    if not set(selected).issubset({option.option_key for option in question.options}):
        raise HTTPException(status_code=422, detail="答案包含无效选项")
    answer_is_correct = is_correct(question, selected)
    progress = get_or_create_progress(db, question.id)
    update_progress(progress, selected, answer_is_correct)
    progress.last_answered_at = datetime.now(timezone.utc)
    db.add(PracticeAnswer(question_id=question.id, selected_options=json.dumps(selected), is_correct=answer_is_correct))
    db.commit()
    return {"correct": answer_is_correct, "selected_options": selected, "correct_options": correct_options(question), "explanation": question.explanation}


@router.patch("/questions/{question_id}/progress")
def set_progress(question_id: str, payload: ProgressUpdateRequest, db: Session = Depends(get_db)) -> dict:
    get_question_or_404(db, question_id)
    progress = get_or_create_progress(db, question_id)
    progress.mastery = payload.mastery
    bookmark = db.get(Bookmark, question_id)
    auto_bookmarked = payload.mastery in {"weak", "uncertain"}
    if auto_bookmarked and not bookmark:
        bookmark = Bookmark(question_id=question_id)
        db.add(bookmark)
    db.commit()
    return {"question_id": question_id, "mastery": progress.mastery, "bookmarked": bookmark is not None, "auto_bookmarked": auto_bookmarked}


@router.put("/questions/{question_id}/bookmark")
def set_bookmark(question_id: str, payload: BookmarkRequest, db: Session = Depends(get_db)) -> dict:
    get_question_or_404(db, question_id)
    bookmark = db.get(Bookmark, question_id)
    if payload.bookmarked and not bookmark:
        db.add(Bookmark(question_id=question_id))
    elif not payload.bookmarked and bookmark:
        db.delete(bookmark)
    db.commit()
    return {"question_id": question_id, "bookmarked": payload.bookmarked}


@router.get("/exam-sets")
def list_exam_sets(track_id: str | None = None, db: Session = Depends(get_db)) -> list[dict]:
    statement = select(ExamSet).options(selectinload(ExamSet.questions)).order_by(ExamSet.display_order)
    if track_id:
        statement = statement.where(ExamSet.track_id == track_id)
    exams = db.scalars(statement).all()
    result = []
    for exam in exams:
        objective_count = db.scalar(
            select(func.count()).select_from(QuestionOption)
            .join(ExamSetQuestion, ExamSetQuestion.question_id == QuestionOption.question_id)
            .where(ExamSetQuestion.exam_set_id == exam.id)
        ) or 0
        result.append({
            "id": exam.id, "track_id": exam.track_id, "title": exam.title,
            "description": exam.description, "scenario": exam.scenario,
            "duration_minutes": exam.duration_minutes, "recommended_score": exam.recommended_score,
            "question_count": len(exam.questions), "auto_scored": objective_count > 0,
            "best_score": db.scalar(select(func.max(ExamAttempt.score)).where(ExamAttempt.exam_set_id == exam.id, ExamAttempt.status == "submitted")) if objective_count else None,
        })
    return result


@router.post("/exam-attempts", status_code=status.HTTP_201_CREATED)
def create_exam(payload: ExamAttemptCreateRequest, db: Session = Depends(get_db)) -> dict:
    exam = db.get(ExamSet, payload.exam_set_id)
    if not exam:
        raise HTTPException(status_code=404, detail="模拟试卷不存在")
    attempt = ExamAttempt(id=str(uuid4()), exam_set_id=exam.id)
    db.add(attempt)
    db.commit()
    return {"id": attempt.id, "exam_set_id": exam.id, "status": attempt.status}


def load_attempt(db: Session, attempt_id: str) -> ExamAttempt:
    question_path = selectinload(ExamAttempt.exam_set).selectinload(ExamSet.questions).selectinload(ExamSetQuestion.question)
    attempt = db.scalar(
        select(ExamAttempt).where(ExamAttempt.id == attempt_id).options(
            selectinload(ExamAttempt.answers), question_path.selectinload(Question.options),
            question_path.selectinload(Question.track), question_path.selectinload(Question.progress),
            question_path.selectinload(Question.bookmark),
        )
    )
    if not attempt:
        raise HTTPException(status_code=404, detail="考试记录不存在")
    return attempt


@router.get("/exam-attempts/{attempt_id}")
def get_attempt(attempt_id: str, db: Session = Depends(get_db)) -> dict:
    attempt = load_attempt(db, attempt_id)
    answers = {answer.question_id: answer for answer in attempt.answers}
    return {
        "id": attempt.id, "exam_set_id": attempt.exam_set_id, "title": attempt.exam_set.title,
        "status": attempt.status, "scenario": attempt.exam_set.scenario,
        "duration_minutes": attempt.exam_set.duration_minutes, "elapsed_seconds": attempt.elapsed_seconds,
        "questions": [{**serialize_question(link.question), "position": link.position,
            "selected_options": json.loads(answers[link.question_id].selected_options) if link.question_id in answers else [],
            "marked": answers[link.question_id].marked if link.question_id in answers else False,
        } for link in attempt.exam_set.questions],
    }


@router.put("/exam-attempts/{attempt_id}/answers/{question_id}")
def save_exam_answer(attempt_id: str, question_id: str, payload: ExamAnswerRequest, db: Session = Depends(get_db)) -> dict:
    attempt = load_attempt(db, attempt_id)
    if attempt.status != "in_progress":
        raise HTTPException(status_code=409, detail="考试已经提交")
    questions = {link.question_id: link.question for link in attempt.exam_set.questions}
    if question_id not in questions:
        raise HTTPException(status_code=400, detail="题目不属于当前试卷")
    selected = normalize_options(payload.selected_options)
    question = questions[question_id]
    allowed = {"DONE"} if not question.options else {option.option_key for option in question.options}
    if not set(selected).issubset(allowed):
        raise HTTPException(status_code=422, detail="答案包含无效选项")
    answer = db.scalar(select(ExamAnswer).where(ExamAnswer.attempt_id == attempt.id, ExamAnswer.question_id == question_id))
    if not answer:
        answer = ExamAnswer(attempt_id=attempt.id, question_id=question_id)
        db.add(answer)
    answer.selected_options = json.dumps(selected)
    answer.marked = payload.marked
    attempt.elapsed_seconds = max(attempt.elapsed_seconds, payload.elapsed_seconds)
    db.commit()
    return {"saved": True, "question_id": question_id}


def build_result(attempt: ExamAttempt) -> dict:
    answers = {answer.question_id: answer for answer in attempt.answers}
    objective_questions = [link for link in attempt.exam_set.questions if link.question.options]
    total = len(objective_questions)
    percentage = round(attempt.score / total * 100, 1) if total else None
    completed_count = sum(
        int(bool(json.loads(answer.selected_options))) for answer in answers.values()
    )
    return {
        "id": attempt.id, "exam_set_id": attempt.exam_set_id, "title": attempt.exam_set.title,
        "status": attempt.status, "score": attempt.score, "total_score": total,
        "correct_count": sum(int(answer.is_correct is True) for answer in answers.values()),
        "question_count": len(attempt.exam_set.questions), "evaluated_count": total,
        "completed_count": completed_count, "percentage": percentage,
        "recommended_score": attempt.exam_set.recommended_score,
        "recommended_passed": percentage >= attempt.exam_set.recommended_score if percentage is not None else None,
        "elapsed_seconds": attempt.elapsed_seconds,
    }


@router.post("/exam-attempts/{attempt_id}/submit")
def submit_exam(attempt_id: str, payload: ExamSubmitRequest, db: Session = Depends(get_db)) -> dict:
    attempt = load_attempt(db, attempt_id)
    if attempt.status == "submitted":
        return build_result(attempt)
    answers = {answer.question_id: answer for answer in attempt.answers}
    score = 0
    for link in attempt.exam_set.questions:
        question = link.question
        answer = answers.get(question.id)
        selected = json.loads(answer.selected_options) if answer else []
        answer_is_correct = is_correct(question, selected) if question.options else None
        if not answer:
            answer = ExamAnswer(attempt_id=attempt.id, question_id=question.id, selected_options="[]")
            db.add(answer)
            answers[question.id] = answer
        answer.is_correct = answer_is_correct
        score += int(answer_is_correct is True)
        progress = get_or_create_progress(db, question.id)
        if answer_is_correct is None:
            progress.attempts += 1
            progress.last_answer = "[]"
        else:
            update_progress(progress, selected, answer_is_correct)
        progress.last_answered_at = datetime.now(timezone.utc)
    attempt.score = score
    attempt.status = "submitted"
    attempt.elapsed_seconds = max(attempt.elapsed_seconds, payload.elapsed_seconds)
    attempt.submitted_at = datetime.now(timezone.utc)
    db.commit()
    return build_result(load_attempt(db, attempt.id))


@router.get("/exam-attempts/{attempt_id}/result")
def exam_result(attempt_id: str, db: Session = Depends(get_db)) -> dict:
    attempt = load_attempt(db, attempt_id)
    if attempt.status != "submitted":
        raise HTTPException(status_code=409, detail="考试尚未提交")
    return build_result(attempt)


@router.get("/exam-attempts/{attempt_id}/review")
def exam_review(attempt_id: str, db: Session = Depends(get_db)) -> dict:
    attempt = load_attempt(db, attempt_id)
    if attempt.status != "submitted":
        raise HTTPException(status_code=409, detail="考试尚未提交")
    answers = {answer.question_id: answer for answer in attempt.answers}
    return {"id": attempt.id, "title": attempt.exam_set.title, "scenario": attempt.exam_set.scenario,
        "questions": [{**serialize_question(link.question, include_answer=True), "position": link.position,
            "selected_options": json.loads(answers[link.question_id].selected_options),
            "is_correct": answers[link.question_id].is_correct,
        } for link in attempt.exam_set.questions]}


@router.get("/statistics/overview")
def overview(db: Session = Depends(get_db)) -> dict:
    total = db.scalar(select(func.count()).select_from(Question).where(Question.enabled.is_(True))) or 0
    attempted = db.scalar(select(func.count()).select_from(QuestionProgress).where(QuestionProgress.attempts > 0)) or 0
    attempts = db.scalar(select(func.sum(QuestionProgress.attempts))) or 0
    correct = db.scalar(select(func.sum(QuestionProgress.correct_count))) or 0
    evaluated = db.scalar(select(func.sum(QuestionProgress.correct_count + QuestionProgress.wrong_count))) or 0
    wrong = db.scalar(select(func.count()).select_from(QuestionProgress).where(QuestionProgress.wrong_count > 0)) or 0
    bookmarks = db.scalar(select(func.count()).select_from(Bookmark)) or 0
    exams = db.scalar(select(func.count()).select_from(ExamAttempt).where(ExamAttempt.status == "submitted")) or 0
    return {"total_questions": total, "attempted_questions": attempted, "total_attempts": attempts,
        "correct_attempts": correct, "accuracy": round(correct / evaluated * 100, 1) if evaluated else 0,
        "wrong_questions": wrong, "bookmarks": bookmarks, "exams_completed": exams}
