"""Convert all TOGAF mock-test Markdown sources into one deterministic seed."""

from __future__ import annotations

import json
import re
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
WORKSPACE_DIR = BACKEND_DIR.parents[1]
ORIGINAL_SOURCE = WORKSPACE_DIR / "TOGAF_Combined_模拟题.md"
COVERAGE_SOURCE = WORKSPACE_DIR / "TOGAF_课程资料覆盖_新增模拟题.md"
COMBINED_CD_SOURCE = WORKSPACE_DIR / "TOGAF_课程资料覆盖_追加Combined模拟题_C-D.md"
FOUNDATION_EXTRA_SOURCE = WORKSPACE_DIR / "TOGAF_Foundation_新增3套完整测试题.md"
PRACTITIONER_EXTRA_SOURCE = WORKSPACE_DIR / "TOGAF_Practitioner_新增3套90分钟情景测试题.md"
SOURCE_FILES = (
    ORIGINAL_SOURCE,
    COVERAGE_SOURCE,
    COMBINED_CD_SOURCE,
    FOUNDATION_EXTRA_SOURCE,
    PRACTITIONER_EXTRA_SOURCE,
)
OUTPUT_FILE = BACKEND_DIR / "app" / "data" / "questions.json"

CHINESE_NUMBERS = {"一": 1, "二": 2, "三": 3}
LETTERS_TO_SET = {"A": 4, "B": 5, "C": 6, "D": 7}
EXTRA_SET_NUMBERS = {"一": 8, "二": 9, "三": 10}

TRACKS = {
    "Foundation": {
        "id": "foundation",
        "name": "TOGAF Foundation",
        "description": "核心概念、ADM、架构内容、治理与持续变更。",
        "recommended_score": 80,
        "display_order": 1,
        "expected_count": 40,
        "duration_minutes": 60,
    },
    "Practitioner": {
        "id": "practitioner",
        "name": "TOGAF Practitioner",
        "description": "通过业务场景训练阶段判断、权衡与架构治理决策。",
        "recommended_score": 75,
        "display_order": 2,
        "expected_count": 8,
        "duration_minutes": 30,
    },
}

AnswerMap = dict[int, tuple[list[str], str]]


def clean(value: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", value.strip())


def markdown_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def parse_standard_answers(answer_text: str) -> AnswerMap:
    """Parse | number | answer | explanation | tables."""
    answers: AnswerMap = {}
    for match in re.finditer(
        r"(?m)^\|\s*(\d+)\s*\|\s*([A-D]+)\s*\|\s*(.*?)\s*\|\s*$",
        answer_text,
    ):
        answers[int(match.group(1))] = ([match.group(2)[0]], clean(match.group(3)))
    return answers


def parse_ranked_answers(answer_text: str) -> AnswerMap:
    """Parse Practitioner best/second/third/worst tables, using best for exact scoring."""
    answers: AnswerMap = {}
    for match in re.finditer(
        r"(?m)^\|\s*(\d+)\s*\|\s*([A-D])\s*\|\s*([A-D])\s*\|\s*([A-D])\s*\|\s*([A-D])\s*\|\s*(.*?)\s*\|\s*$",
        answer_text,
    ):
        number = int(match.group(1))
        best, second, third, worst, reason = match.groups()[1:]
        explanation = clean(
            f"{reason}\n\n参考排序：{best}（最佳） > {second}（次优） > "
            f"{third}（再次） > {worst}（最差）。本应用以最佳答案判定正确。"
        )
        answers[number] = ([best], explanation)
    return answers


def parse_answer_grid(answer_text: str) -> AnswerMap:
    """Parse Combined C/D Foundation tables containing rows of 10 numbers and answers."""
    rows = [markdown_cells(line) for line in answer_text.splitlines() if line.strip().startswith("|")]
    answers: AnswerMap = {}
    for index in range(len(rows) - 2):
        numbers, separator, choices = rows[index:index + 3]
        if not numbers or not all(cell.isdigit() for cell in numbers):
            continue
        if len(separator) != len(numbers) or not all(set(cell) <= {":", "-"} for cell in separator):
            continue
        if len(choices) != len(numbers) or not all(re.fullmatch(r"[A-D]", cell) for cell in choices):
            continue
        for number, choice in zip(numbers, choices, strict=True):
            answers[int(number)] = (
                [choice],
                f"最佳答案为 {choice}。本追加卷未提供逐题文字解析，建议结合题干涉及的 TOGAF 概念复盘。",
            )
    return answers


def question_matches(question_text: str) -> list[re.Match[str]]:
    return list(re.finditer(r"(?m)^(\d+)\.\s+(.+?)\s*$", question_text))


def build_set(
    *,
    track_label: str,
    set_number: int,
    title: str,
    question_text: str,
    answers: AnswerMap,
    scenario: str | None = None,
    question_type: str = "single",
    duration_minutes: int | None = None,
    description: str | None = None,
) -> tuple[list[dict], dict]:
    config = TRACKS[track_label]
    set_id = f"{config['id']}-{set_number}"
    matches = question_matches(question_text)
    expected = config["expected_count"]
    if len(matches) != expected:
        raise ValueError(f"{set_id}: expected {expected} questions, found {len(matches)}")
    if len(answers) != expected:
        raise ValueError(f"{set_id}: expected {expected} answers, found {len(answers)}")

    questions: list[dict] = []
    question_ids: list[str] = []
    for index, match in enumerate(matches):
        number = int(match.group(1))
        end = matches[index + 1].start() if index + 1 < len(matches) else len(question_text)
        block = question_text[match.end():end]
        options = list(re.finditer(r"(?m)^\s+([A-D])\.\s+(.+?)\s*$", block))
        expected_options = 0 if question_type == "essay" else 4
        if len(options) != expected_options:
            raise ValueError(
                f"{set_id} question {number}: expected {expected_options} options, found {len(options)}"
            )
        if number not in answers:
            raise ValueError(f"{set_id} question {number}: answer is missing")
        answer, explanation = answers[number]
        question_id = f"{set_id}-q{number:03d}"
        question_ids.append(question_id)
        questions.append(
            {
                "id": question_id,
                "track_id": config["id"],
                "source_set": set_id,
                "number": number,
                "type": question_type,
                "content": clean(match.group(2)),
                "scenario": scenario,
                "answer": answer,
                "explanation": explanation,
                "options": [
                    {"key": option.group(1), "content": clean(option.group(2))}
                    for option in options
                ],
            }
        )

    exam_set = {
        "id": set_id,
        "track_id": config["id"],
        "title": title,
        "description": description or (
            f"{expected} 道原创自测题；建议正确率达到 {config['recommended_score']}%。"
        ),
        "scenario": scenario,
        "duration_minutes": duration_minutes or config["duration_minutes"],
        "recommended_score": config["recommended_score"],
        "display_order": config["display_order"] * 100 + set_number,
        "question_ids": question_ids,
    }
    return questions, exam_set


def parse_original_source(path: Path) -> tuple[list[dict], list[dict]]:
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(r"(?m)^## (Foundation|Practitioner) 模拟题（([一二三])）\s*$")
    matches = list(pattern.finditer(text))
    if len(matches) != 6:
        raise ValueError(f"{path.name}: expected 6 sets, found {len(matches)}")
    questions: list[dict] = []
    exam_sets: list[dict] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[match.end():end]
        track_label, chinese_number = match.groups()
        scenario_match = re.search(r"### 场景\s*(.*?)\s*### 题目", block, re.S)
        scenario = clean(scenario_match.group(1)) if scenario_match else None
        body = re.search(r"### 题目\s*(.*?)\s*### 答案与解析\s*(.*)", block, re.S)
        if not body:
            raise ValueError(f"{path.name}: missing question/answer section after {match.group(0)}")
        set_questions, exam = build_set(
            track_label=track_label,
            set_number=CHINESE_NUMBERS[chinese_number],
            title=f"{track_label} 模拟题（{chinese_number}）",
            question_text=body.group(1),
            answers=parse_standard_answers(body.group(2)),
            scenario=scenario,
        )
        questions.extend(set_questions)
        exam_sets.append(exam)
    return questions, exam_sets


def parse_coverage_source(path: Path) -> tuple[list[dict], list[dict]]:
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"(?m)^## (Foundation|Practitioner) 模拟题（课程覆盖版 ([AB])）\s*$"
    )
    matches = list(pattern.finditer(text))
    if len(matches) != 4:
        raise ValueError(f"{path.name}: expected 4 sets, found {len(matches)}")
    questions: list[dict] = []
    exam_sets: list[dict] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[match.end():end]
        track_label, letter = match.groups()
        scenario_match = re.search(r"### 场景\s*(.*?)\s*### 题目", block, re.S)
        scenario = clean(scenario_match.group(1)) if scenario_match else None
        if track_label == "Foundation":
            body = re.search(r"### 题目\s*(.*?)\s*### 答案与解析\s*(.*)", block, re.S)
            answer_parser = parse_standard_answers
        else:
            body = re.search(r"### 题目\s*(.*?)\s*### 答案排序与解析\s*(.*)", block, re.S)
            answer_parser = parse_ranked_answers
        if not body:
            raise ValueError(f"{path.name}: missing question/answer section after {match.group(0)}")
        set_questions, exam = build_set(
            track_label=track_label,
            set_number=LETTERS_TO_SET[letter],
            title=f"{track_label} 课程覆盖版 {letter}",
            question_text=body.group(1),
            answers=answer_parser(body.group(2)),
            scenario=scenario,
        )
        questions.extend(set_questions)
        exam_sets.append(exam)
    return questions, exam_sets


def parse_combined_cd_source(path: Path) -> tuple[list[dict], list[dict]]:
    text = path.read_text(encoding="utf-8")
    combined_pattern = re.compile(r"(?m)^# Combined 模拟测试 ([CD])\s*$")
    combined_matches = list(combined_pattern.finditer(text))
    if len(combined_matches) != 2:
        raise ValueError(f"{path.name}: expected Combined C and D")
    questions: list[dict] = []
    exam_sets: list[dict] = []
    for index, combined_match in enumerate(combined_matches):
        end = combined_matches[index + 1].start() if index + 1 < len(combined_matches) else len(text)
        block = text[combined_match.end():end]
        letter = combined_match.group(1)
        foundation = re.search(
            rf"## {letter}1：Foundation（40题）\s*(.*?)\s*### {letter}1答案\s*(.*?)\s*## {letter}2：Practitioner（8题）",
            block,
            re.S,
        )
        practitioner = re.search(
            rf"## {letter}2：Practitioner（8题）\s*### 场景\s*(.*?)\s*(?=^1\.)"
            rf"(.*?)\s*### {letter}2评分参考\s*(.*)",
            block,
            re.S | re.M,
        )
        if not foundation or not practitioner:
            raise ValueError(f"{path.name}: could not parse Combined {letter}")

        set_number = LETTERS_TO_SET[letter]
        foundation_questions, foundation_exam = build_set(
            track_label="Foundation",
            set_number=set_number,
            title=f"Foundation Combined {letter}",
            question_text=foundation.group(1),
            answers=parse_answer_grid(foundation.group(2)),
        )
        scenario = clean(practitioner.group(1))
        practitioner_questions, practitioner_exam = build_set(
            track_label="Practitioner",
            set_number=set_number,
            title=f"Practitioner Combined {letter}",
            question_text=practitioner.group(2),
            answers=parse_ranked_answers(practitioner.group(3)),
            scenario=scenario,
        )
        questions.extend(foundation_questions)
        questions.extend(practitioner_questions)
        exam_sets.extend((foundation_exam, practitioner_exam))
    return questions, exam_sets


def parse_foundation_extra_source(path: Path) -> tuple[list[dict], list[dict]]:
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(r"(?m)^# Foundation 测试([一二三])\s*$")
    matches = list(pattern.finditer(text))
    if len(matches) != 3:
        raise ValueError(f"{path.name}: expected 3 Foundation sets, found {len(matches)}")
    questions: list[dict] = []
    exam_sets: list[dict] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[match.end():end]
        body = re.search(r"## 题目\s*(.*?)\s*## 答案与解析\s*(.*)", block, re.S)
        if not body:
            raise ValueError(f"{path.name}: missing question/answer section after {match.group(0)}")
        chinese_number = match.group(1)
        set_questions, exam = build_set(
            track_label="Foundation",
            set_number=EXTRA_SET_NUMBERS[chinese_number],
            title=f"Foundation 新增测试{chinese_number}",
            question_text=body.group(1),
            answers=parse_standard_answers(body.group(2)),
        )
        questions.extend(set_questions)
        exam_sets.append(exam)
    return questions, exam_sets


def parse_open_answers(answer_text: str) -> AnswerMap:
    answer_text = answer_text.split("\n---", 1)[0]
    matches = list(re.finditer(r"(?m)^### 第(\d+)题\s*$", answer_text))
    answers: AnswerMap = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(answer_text)
        explanation = clean(answer_text[match.end():end])
        answers[int(match.group(1))] = ([], explanation)
    return answers


def parse_practitioner_extra_source(path: Path) -> tuple[list[dict], list[dict]]:
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(r"(?m)^# Practitioner 情景测试([一二三])：(.+?)\s*$")
    matches = list(pattern.finditer(text))
    if len(matches) != 3:
        raise ValueError(f"{path.name}: expected 3 Practitioner sets, found {len(matches)}")
    questions: list[dict] = []
    exam_sets: list[dict] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[match.end():end]
        body = re.search(
            r"## 案例背景\s*(.*?)\s*## 题目\s*(.*?)\s*## 详细参考答案\s*(.*)",
            block,
            re.S,
        )
        if not body:
            raise ValueError(f"{path.name}: missing scenario/question/answer section after {match.group(0)}")
        chinese_number, subject = match.groups()
        set_questions, exam = build_set(
            track_label="Practitioner",
            set_number=EXTRA_SET_NUMBERS[chinese_number],
            title=f"Practitioner 情景测试{chinese_number}：{clean(subject)}",
            question_text=body.group(2),
            answers=parse_open_answers(body.group(3)),
            scenario=clean(body.group(1)),
            question_type="essay",
            duration_minutes=90,
            description="8 道开放式情景题，建议 90 分钟完成；交卷后对照详细参考答案进行自评。",
        )
        questions.extend(set_questions)
        exam_sets.append(exam)
    return questions, exam_sets


def parse_all_sources() -> dict:
    missing = [str(path) for path in SOURCE_FILES if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing TOGAF source files: {', '.join(missing)}")
    questions: list[dict] = []
    exam_sets: list[dict] = []
    for parser, path in (
        (parse_original_source, ORIGINAL_SOURCE),
        (parse_coverage_source, COVERAGE_SOURCE),
        (parse_combined_cd_source, COMBINED_CD_SOURCE),
        (parse_foundation_extra_source, FOUNDATION_EXTRA_SOURCE),
        (parse_practitioner_extra_source, PRACTITIONER_EXTRA_SOURCE),
    ):
        source_questions, source_exams = parser(path)
        questions.extend(source_questions)
        exam_sets.extend(source_exams)
    if len({question["id"] for question in questions}) != len(questions):
        raise ValueError("Duplicate question IDs found")
    if len({exam["id"] for exam in exam_sets}) != len(exam_sets):
        raise ValueError("Duplicate exam-set IDs found")
    return {
        "source_note": "原创学习材料，不是 The Open Group 官方题库；考试规则以官方说明为准。",
        "source_files": [path.name for path in SOURCE_FILES],
        "tracks": list(TRACKS.values()),
        "questions": questions,
        "exam_sets": sorted(exam_sets, key=lambda exam: exam["display_order"]),
    }


def parse_source(path: Path) -> dict:
    """Backward-compatible helper used by older callers and focused tests."""
    questions, exam_sets = parse_original_source(path)
    return {
        "source_note": "原创学习材料，不是 The Open Group 官方题库；考试规则以官方说明为准。",
        "tracks": list(TRACKS.values()),
        "questions": questions,
        "exam_sets": exam_sets,
    }


def main() -> None:
    payload = parse_all_sources()
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Wrote {len(payload['questions'])} questions from {len(payload['source_files'])} sources "
        f"and {len(payload['exam_sets'])} exam sets to {OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()
