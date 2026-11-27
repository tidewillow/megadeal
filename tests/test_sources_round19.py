from pathlib import Path

import pytest

from megadeal.classify import _classification_text, category_for, classify, method_for
from megadeal.sources import _hotukdeals_items

FIXTURE = Path(__file__).parent / "fixtures" / "round18" / "hotukdeals-feed.xml"
SOURCE = {"name": "HotUKDeals public feed", "kind": "hotukdeals",
          "url": "https://www.hotukdeals.com/rss/tag/freebies"}


@pytest.mark.parametrize("prefix,category", [
    ("A Tiny Sticker Tale", "game"),
    ("Bread and Fred", "game"),
    ("Free Cruise eSIM", "other"),
    ("Choose one of 4 free thriller eBooks", "media"),
    ("FREE Chocomel", "other"),
])
def test_hotukdeals_fixture_categories(prefix, category):
    items = _hotukdeals_items(FIXTURE.read_text(encoding="utf-8"), SOURCE)
    matches = [item for item in items if item["title"].startswith(prefix)]
    assert len(matches) == 1
    item = matches[0]
    assert classify(item["title"], item["snippet"])["category"] == category


@pytest.mark.parametrize("url", [
    "https://store.epicgames.com/en-US/p/free-trial",
    "HTTP://store.epicgames.com/en-US/p/free-trial",
    "www.epicgames.com/free-trial",
    "free-trial.com", "free-trial.top", "free-trial.net",
    "free-trial.org", "free-trial.io", "free-trial.co.uk",
])
@pytest.mark.parametrize("in_snippet", [False, True])
def test_urls_do_not_supply_category_or_method_keywords(url, in_snippet):
    title, snippet = ("Ordinary offer", url) if in_snippet else (url, "")
    assert category_for(title, snippet) == "other"
    assert method_for(title, snippet) == "paid"


@pytest.mark.parametrize("text", ["v2.0", "e.g.", "U.S.", "ordinary words"])
def test_non_url_text_is_preserved(text):
    assert _classification_text(text).strip() == text.casefold()


@pytest.mark.parametrize("title", ["Free .com domain at Namecheap", "Free .top domain"])
def test_genuine_domain_deals_are_preserved(title):
    assert category_for(title) == "domain"
    assert method_for(title) == "free"


@pytest.mark.parametrize("text", ["Download the app", "registered office", "Central Office"])
def test_claim_and_legal_boilerplate_is_not_software(text):
    assert category_for(text) == "other"


@pytest.mark.parametrize("title", [
    "Free photo app on the App Store", "Appstore offer", "Google Play offer",
    "Play Store offer", "iOS app offer", "Android app offer", "Mobile app offer",
])
def test_app_phrases_are_software(title):
    assert category_for(title) == "software"


@pytest.mark.parametrize("title", [
    "Microsoft Office", "MS Office", "Office 365", "Office 2021", "Office 2024",
    "Office 2019", "Office 2016", "Microsoft Office 2021 license", "Office license",
])
def test_office_phrases_and_license_are_software(title):
    assert category_for(title) == "software"


@pytest.mark.parametrize("keyword", ["ebook", "ebooks", "e-book", "kindle", "audiobook", "audiobooks"])
def test_media_keywords_take_priority_over_software(keyword):
    assert category_for(f"Free {keyword}", "Google Play Books and Audio App") == "media"


def test_games_take_priority_over_software():
    assert category_for("Free Steam game", "Software license") == "game"
