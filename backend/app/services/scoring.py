from __future__ import annotations

import json

from app.models import Question, QuestionProgress


def normalize_options(options: list[str]) -> list[str]:
    return sorted({option.strip().upper() for option in options if option.strip()})


def correct_options(question: Question) -> list[str]:
    return sorted(option.option_key for option in question.options if option.is_correct)


def is_correct(question: Question, selected_options: list[str]) -> bool:
    return normalize_options(selected_options) == correct_options(question)


def update_progress(progress: QuestionProgress, selected: list[str], answer_is_correct: bool) -> None:
    progress.attempts += 1
    progress.correct_count += int(answer_is_correct)
    progress.wrong_count += int(not answer_is_correct)
    progress.last_answer = json.dumps(normalize_options(selected), ensure_ascii=False)

