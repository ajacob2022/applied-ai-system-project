import pytest

from src.assistant import MusicAssistant, compose_answer, retrieve, validate_query


@pytest.fixture(scope="module")
def assistant():
    return MusicAssistant()


def test_retrieval_finds_workout_doc(assistant):
    hits = retrieve("music for the gym workout", assistant.docs)
    assert hits[0][0]["id"] == "workout"


def test_retrieved_docs_shape_profile(assistant):
    result = assistant.ask("chill music for studying")
    assert "study" in result["sources"]
    assert result["profile"]["genre"] == "lofi"
    assert result["recommendations"][0][0]["genre"] == "lofi"


def test_direct_keyword_overrides_retrieval(assistant):
    result = assistant.ask("rock for the gym")
    assert result["profile"]["genre"] == "rock"
    assert result["recommendations"][0][0]["title"] == "Storm Runner"


def test_recommendations_only_come_from_catalog(assistant):
    titles = {s["title"] for s in assistant.songs}
    result = assistant.ask("party with friends")
    assert all(song["title"] in titles for song, _, _ in result["recommendations"])


def test_confidence_is_between_zero_and_one(assistant):
    result = assistant.ask("romantic dinner date")
    assert 0.0 <= result["confidence"] <= 1.0


@pytest.mark.parametrize("bad", ["", "   ", "12345", "x" * 301], ids=["empty", "spaces", "digits", "too_long"])
def test_validate_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        validate_query(bad)


def test_unknown_request_is_refused(assistant):
    result = assistant.ask("asdfgh qwerty")
    assert result["ok"] is False
    assert result["recommendations"] == []


def test_low_confidence_adds_warning(assistant):
    song = assistant.songs[0]
    text = compose_answer("test", [], {"genre": "pop"}, [(song, 1.0, "genre match (+2.0)")], 0.3)
    assert "Warning: low confidence" in text
