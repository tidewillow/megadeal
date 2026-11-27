"""Validated YAML configuration with independent default copies."""

from copy import deepcopy
import logging
import math
from pathlib import Path
import re

import yaml

from .utils import safe_url

logger = logging.getLogger(__name__)
SOURCE_KINDS = {"linuxdo_jina", "v2ex_rss", "v2ex_api", "rss", "linuxsb", "reddit_json",
                "fxtwitter", "github_trending", "rsshub", "pepper_monitor", "hotukdeals",
                "epic_free_games", "cheapshark_free", "gamerpower", "giveawayoftheday", "librivox", "itchio"}


def validate_source_url(url):
    from urllib.parse import urlsplit

    host = (urlsplit(url).hostname or "").lower().rstrip(".") if isinstance(url, str) else ""
    if any(host == domain or host.endswith("." + domain) for domain in ("smzdm.com", "goofish.com", "xianyu.com", "2.taobao.com", "x.com", "twitter.com")) or "jiji" in host.split("."):
        raise ValueError("Direct collection from this site is not supported; use permitted public feeds")


DEFAULT_CONFIG = {
    "language": "zh",
    "token_ttl_days": 90,
    "database": "megadeal.db",
    "poll_interval_seconds": 600,
    "source_timeout_seconds": 10,
    "expire_days": 14,
    "min_score": 0,
    "sources": [
        {"name": "Linux Do Welfare", "kind": "linuxdo_jina",
         "url": "https://r.jina.ai/https://linux.do/c/welfare/36.rss", "enabled": True},
        {"name": "V2EX Promotions", "kind": "v2ex_rss",
         "url": "https://www.v2ex.com/feed/promotions.xml", "enabled": True},
        {"name": "V2EX Hot", "kind": "v2ex_api",
         "url": "https://www.v2ex.com/api/topics/hot.json", "enabled": True},
        {"name": "V2EX Latest", "kind": "v2ex_api",
         "url": "https://www.v2ex.com/api/topics/latest.json", "enabled": True},
        {"name": "NodeSeek", "kind": "rss", "url": "https://rss.nodeseek.com/", "enabled": True},
        {"name": "linux.sb", "kind": "linuxsb", "url": "https://linux.sb/", "enabled": True},
        {"name": "Reddit Freebies", "kind": "reddit_json", "url": "https://www.reddit.com/r/freebies/.json", "enabled": False},
        {"name": "Reddit Deals", "kind": "reddit_json", "url": "https://www.reddit.com/r/deals/.json", "enabled": False},
        {"name": "Reddit PaidForFree", "kind": "reddit_json", "url": "https://www.reddit.com/r/PaidForFree/.json", "enabled": False},
        {"name": "FxTwitter", "kind": "fxtwitter", "url": "https://fxtwitter.com/example", "enabled": False},
        {"name": "GitHub Trending", "kind": "github_trending", "url": "https://github.com/trending", "enabled": False},
        {"name": "RSSHub", "kind": "rsshub", "url": "", "enabled": False},
        {"name": "Pepper public feed", "kind": "pepper_monitor", "url": "", "enabled": False},
        {"name": "HotUKDeals public feed", "kind": "hotukdeals",
         "url": "https://www.hotukdeals.com/rss/tag/freebies", "enabled": True},
        {"name": "Epic Games free games", "kind": "epic_free_games",
         "url": "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions"
                "?locale=en-US&country=US&allowCountries=US", "enabled": True},
        {"name": "CheapShark free Steam deals", "kind": "cheapshark_free",
         "url": "https://www.cheapshark.com/api/1.0/deals?storeID=1&upperPrice=0", "enabled": True},
        {"name": "GamerPower giveaways", "kind": "gamerpower",
         "url": "https://www.gamerpower.com/api/giveaways", "enabled": True},
        {"name": "Giveaway of the Day", "kind": "giveawayoftheday",
         "url": "https://feeds.feedburner.com/giveawayoftheday/feed", "enabled": True},
        {"name": "LibriVox new audiobooks", "kind": "librivox",
         "url": "https://librivox.org/api/feed/audiobooks/", "enabled": True},
        {"name": "itch.io new free games", "kind": "itchio",
         "url": "https://itch.io/games/newest.xml", "enabled": True},
    ],
    "rss_feeds": [],
    "email_only": True,
    # Round 15 fence: auto-claim/auto-enroll is OFF unless both flags are
    # set. It applies only to the user's own account and carries a
    # disclaimer; no auto-claim exists in this codebase today.
    "auto_claim": False,
    "auto_claim_disclaimer_ack": False,
    "quiet_hours": "23:00-07:00",
    "llm": {"base_url": "", "model": "gpt-4o-mini"},
    "notify": {"enabled": True, "min_score": 70, "targets": [],
               "events": {"new_high_value": True, "trial_expiring": True, "source_down": True,
                          "watch_new": True, "watch_retracted": True},
               "digest_max_items": 5, "digest_sections": [{"title": "Today's best"}]},
    "price_rules": [],
    "trial_reminder_days_before": [7, 3, 1],
    "watch_keywords": [],
    "snapshot_path": "data/snapshots",
    "openverse_api_key": "",
    "pexels_api_key": "",
    "pixabay_api_key": "",
    "unsplash_api_key": "",
    "freesound_token": "",
    "google_fonts_api_key": "",
    "opds_root": "data/catalog-src",
    "media_preview_root": "data/previews",
    "reminder_time": "09:00",
    "timezone": "Asia/Shanghai",
    "trial_reminder_repeat_days": 1,
    "reminder_targets": {},
    "daily_digest_enabled": False,
    "blocked_words": [],
    "activity_retention_hours": 72,
    "max_watches": 50,
    "ttl_seconds": {"prices": 300, "history": 86400, "feeds": 600},
    "source_limits": {},
    "source_intervals": {},
    "time_between_checks": 2,
    "api_require_token": False,
}


def validate_config(config):
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a YAML mapping")
    result = deepcopy(DEFAULT_CONFIG)
    result.update(deepcopy(config))
    if not isinstance(result["language"], str) or result["language"] not in {"zh", "en"}:
        raise ValueError("language must be zh or en")
    ttl = result["token_ttl_days"]
    if type(ttl) not in (int, float) or not math.isfinite(ttl) or not 0 < ttl <= 36500:
        raise ValueError("token_ttl_days must be positive and at most 36500")
    timeout = result["source_timeout_seconds"]
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 15:
        raise ValueError("source_timeout_seconds must be greater than zero and at most 15")
    for key in ("llm", "notify"):
        if not isinstance(result[key], dict):
            raise ValueError(key + " must be a mapping")
        result[key] = {**deepcopy(DEFAULT_CONFIG[key]), **result[key]}
    notify = result["notify"]
    if not isinstance(notify["events"], dict):
        raise ValueError("notify.events must be a mapping")
    notify["events"] = {**DEFAULT_CONFIG["notify"]["events"], **notify["events"]}
    if type(result["email_only"]) is not bool or type(notify["enabled"]) is not bool:
        raise ValueError("email_only and notify.enabled must be booleans")
    if type(result["auto_claim"]) is not bool or type(result["auto_claim_disclaimer_ack"]) is not bool:
        raise ValueError("auto_claim and auto_claim_disclaimer_ack must be booleans")
    if any(type(value) is not bool for value in notify["events"].values()):
        raise ValueError("Notification event toggles must be booleans")
    quiet = result["quiet_hours"]
    if not isinstance(quiet, str) or (quiet and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d-(?:[01]\d|2[0-3]):[0-5]\d", quiet)):
        raise ValueError("quiet_hours must be HH:MM-HH:MM or empty")
    if type(notify["min_score"]) is not int or not 0 <= notify["min_score"] <= 100:
        raise ValueError("notify.min_score must be between 0 and 100")
    if type(notify["digest_max_items"]) is not int:
        raise ValueError("notify.digest_max_items must be an integer")
    notify["digest_max_items"] = max(3, min(5, notify["digest_max_items"]))
    if not isinstance(notify["targets"], list) or any(not isinstance(target, str) for target in notify["targets"]):
        raise ValueError("notify.targets must be URL strings")
    if not isinstance(notify["digest_sections"], list) or not notify["digest_sections"]:
        raise ValueError("notify.digest_sections must contain a section")
    for section in notify["digest_sections"]:
        if not isinstance(section, dict) or not isinstance(section.get("title"), str) or not section["title"].strip():
            raise ValueError("Digest sections need titles")
        if section.get("min_score") is not None and (type(section["min_score"]) is not int or not 0 <= section["min_score"] <= 100):
            raise ValueError("Section min_score must be between 0 and 100")
        if section.get("email_only") is not None and type(section["email_only"]) is not bool:
            raise ValueError("Section email_only must be boolean")
        if section.get("category") is not None and not isinstance(section["category"], str):
            raise ValueError("Section category must be a string")
    for field in ("base_url", "model"):
        if not isinstance(result["llm"].get(field), str):
            raise ValueError("llm settings must be strings")
    if set(result["llm"]) - {"base_url", "model"}:
        raise ValueError("LLM keys belong in environment variables only")
    if not isinstance(result["price_rules"], list):
        raise ValueError("price_rules must be a list")
    for rule in result["price_rules"]:
        if not isinstance(rule, dict) or not isinstance(rule.get("name"), str) or not rule["name"].strip():
            raise ValueError("Price rules need a name")
        conditions = {"period", "max_price", "min_traffic_gb", "currency", "region"}
        if not any(rule.get(field) is not None for field in conditions):
            raise ValueError("Price rules need at least one condition")
        for field in ("max_price", "min_traffic_gb"):
            if rule.get(field) is not None and (type(rule[field]) not in (int, float) or not math.isfinite(rule[field]) or rule[field] < 0):
                raise ValueError("Price rule numeric conditions must be nonnegative")
        if rule.get("period") is not None and rule["period"] not in {"monthly", "yearly", "quarterly", "one_time"}:
            raise ValueError("Invalid price rule period")
        for field in ("currency", "region"):
            if rule.get(field) is not None and not isinstance(rule[field], str):
                raise ValueError("Price rule currency/region must be strings")
    days = result["trial_reminder_days_before"]
    if not isinstance(days, list) or any(type(day) is not int or day <= 0 for day in days):
        raise ValueError("trial_reminder_days_before must be positive integers")
    if not isinstance(result["watch_keywords"], list) or any(not isinstance(word, str) or not word.strip() for word in result["watch_keywords"]):
        raise ValueError("watch_keywords must be nonempty strings")
    if not isinstance(result["database"], str) or not result["database"].strip():
        raise ValueError("database must be a nonempty string")
    for key in ("poll_interval_seconds", "expire_days", "min_score"):
        value = result[key]
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{key} must be an integer")
        if key == "min_score":
            if not 0 <= value <= 100:
                raise ValueError("min_score must be between 0 and 100")
        elif value <= 0:
            raise ValueError(f"{key} must be positive")
    names = set()
    for key in ("sources", "rss_feeds"):
        if not isinstance(result[key], list):
            raise ValueError(f"{key} must be a list")
        for source in result[key]:
            if not isinstance(source, dict):
                raise ValueError(f"Each {key} entry must be a mapping")
            optional_url = key == "sources" and source.get("kind") in {"rsshub", "hotukdeals", "pepper_monitor"}
            for field in (("name", "kind") if optional_url else ("name", "kind", "url") if key == "sources" else ("name", "url")):
                if not isinstance(source.get(field), str) or not source[field].strip():
                    raise ValueError(f"Each {key} entry needs a nonempty {field}")
                source[field] = source[field].strip()
            if optional_url:
                source.setdefault("url", "")
            if not safe_url(source["url"]) and not (optional_url and source["url"] == ""):
                raise ValueError("Source and RSS feed URLs must be valid HTTP(S) URLs")
            validate_source_url(source["url"])
            if key == "sources" and source["kind"] not in SOURCE_KINDS:
                raise ValueError("Unsupported source kind: " + source["kind"])
            if not isinstance(source.get("enabled", True), bool):
                raise ValueError("Source enabled must be a boolean")
            if not isinstance(source.get("query_ids", []), list) or any(not isinstance(value, str) or not value.strip() for value in source.get("query_ids", [])):
                raise ValueError("query_ids must be a list of nonempty strings")
            from .selfheal import validate_version_headers

            validate_version_headers(source.get("version_headers", []))
            if source["name"] in names:
                raise ValueError("Source names must be unique across sources and rss_feeds")
            names.add(source["name"])
    if not isinstance(result["snapshot_path"], str) or not result["snapshot_path"].strip():
        raise ValueError("snapshot_path must be a nonempty path")
    for key in ("openverse_api_key", "pexels_api_key", "pixabay_api_key", "unsplash_api_key", "freesound_token", "google_fonts_api_key"):
        if not isinstance(result[key], str):
            raise ValueError(key + " must be a string; blank skips keyed mode")
    for key in ("opds_root", "media_preview_root"):
        if not isinstance(result[key], str) or not result[key].strip():
            raise ValueError(key + " must be a nonempty local path")
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

    if not isinstance(result["reminder_time"], str) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", result["reminder_time"]):
        raise ValueError("reminder_time must be HH:MM")
    try:
        ZoneInfo(result["timezone"])
    except (TypeError, ValueError, ZoneInfoNotFoundError):
        raise ValueError("timezone must be an installed IANA timezone") from None
    for key in ("daily_digest_enabled", "api_require_token"):
        if type(result[key]) is not bool:
            raise ValueError(key + " must be boolean")
    for key, lower, upper in (("trial_reminder_repeat_days", 0, 30), ("activity_retention_hours", 1, 168), ("max_watches", 1, 10000), ("time_between_checks", 0, 3600)):
        if type(result[key]) is not int or not lower <= result[key] <= upper:
            raise ValueError(key + " is outside its allowed range")
    if not isinstance(result["blocked_words"], list) or any(not isinstance(word, str) or not word.strip() for word in result["blocked_words"]):
        raise ValueError("blocked_words must be nonempty strings")
    for key in ("source_limits", "source_intervals", "ttl_seconds", "reminder_targets"):
        if not isinstance(result[key], dict):
            raise ValueError(key + " must be a mapping")
    for value in list(result["source_intervals"].values()) + list(result["ttl_seconds"].values()):
        if type(value) is not int or value < 1:
            raise ValueError("Intervals and TTLs must be positive integers")
    return result


def load_config(path="config.yaml"):
    try:
        with Path(path).open(encoding="utf-8") as handle:
            supplied = yaml.safe_load(handle)
    except FileNotFoundError:
        logger.warning("Config file %s not found; using built-in defaults", path)
        supplied = {}
    return validate_config({} if supplied is None else supplied)


def configured_sources(config):
    return [dict(source) for source in config.get("sources", [])] + [
        {**feed, "kind": "rss"} for feed in config.get("rss_feeds", [])
    ]
