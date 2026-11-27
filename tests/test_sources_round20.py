import pytest

from megadeal.classify import category_for


@pytest.mark.parametrize("title,old_category", [
    ("Free machine learning course", "software"),
    ("Machine learning crash course", "software"),
    ("Free ghost story ebook", "vps"),
    ("Free hostel stay guide", "vps"),
    ("Stop ghosting your friends", "vps"),
    ("Macaroni recipe book", "software"),
    ("Macabre tale", "software"),
    ("Hostess etiquette guide", "vps"),
])
@pytest.mark.parametrize("in_snippet", [False, True])
def test_ordinary_words_do_not_match_short_keywords(title, old_category, in_snippet):
    title, snippet = ("Ordinary offer", title) if in_snippet else (title, "")
    assert category_for(title, snippet) != old_category


@pytest.mark.parametrize("title", [
    "Free MacBook Pro discount",
    "iMac bundle deal",
    "Mac mini offer",
    "Mac Pro offer",
    "Mac Studio offer",
    "macOS Sequoia free upgrade",
    "Mac OS offer",
    "Apple Mac offer",
    "Free Mac app for photo editing",
    "Mac apps offer",
])
@pytest.mark.parametrize("in_snippet", [False, True])
def test_mac_product_and_app_phrases_remain_software(title, in_snippet):
    title, snippet = ("Ordinary offer", title) if in_snippet else (title, "")
    assert category_for(title, snippet) == "software"


@pytest.mark.parametrize("title", [
    "Web host offer",
    "Free web hosting for a year",
    "Shared hosting offer",
    "Cloud hosting offer",
    "Hosting plan offer",
    "Hosting service offer",
    "Hosting provider offer",
    "Free hosting for students",
    "Shared hosting plan 90% off",
    "Free hosting plan for students",
])
@pytest.mark.parametrize("in_snippet", [False, True])
def test_web_hosting_phrases_remain_vps(title, in_snippet):
    title, snippet = ("Ordinary offer", title) if in_snippet else (title, "")
    assert category_for(title, snippet) == "vps"
