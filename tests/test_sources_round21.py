import pytest

from megadeal.classify import category_for


@pytest.mark.parametrize("title", [
    "Free Big Finish Audio Book",
    "Audio Books bundle free",
    "Free Audio-Book download",
    "Classic audio book collection",
])
@pytest.mark.parametrize("in_snippet", [False, True])
def test_audio_book_phrases_are_media(title, in_snippet):
    title, snippet = ("Ordinary offer", title) if in_snippet else (title, "")
    assert category_for(title, snippet) == "media"


@pytest.mark.parametrize("title", [
    "Free audio editor",
    "Audio mixer deal",
    "Audio cable free",
])
@pytest.mark.parametrize("in_snippet", [False, True])
def test_bare_audio_does_not_match_media(title, in_snippet):
    title, snippet = ("Ordinary offer", title) if in_snippet else (title, "")
    assert category_for(title, snippet) != "media"


def test_ai_takes_priority_over_audio_book():
    assert category_for("Free AI audio book narrator") == "ai"


def test_single_word_audiobook_remains_media():
    assert category_for("Free audiobook collection") == "media"
