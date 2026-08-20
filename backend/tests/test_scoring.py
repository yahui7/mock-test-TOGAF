from types import SimpleNamespace

from app.services.scoring import is_correct, normalize_options


def make_question(correct: str):
    return SimpleNamespace(options=[SimpleNamespace(option_key=key, is_correct=key == correct) for key in "ABCD"])


def test_normalize_options():
    assert normalize_options([" b ", "A", "B"]) == ["A", "B"]


def test_exact_scoring():
    question = make_question("B")
    assert is_correct(question, ["B"])
    assert not is_correct(question, ["A"])

