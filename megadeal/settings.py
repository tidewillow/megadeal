"""Nonsecret browser settings. Secret values are refused, never persisted."""

from copy import deepcopy
import json
from pathlib import Path
import re

import yaml

from .config import validate_config
from .onboarding import config_changed
from .readonly import ensure_writable
from .utils import local_file, confined_path

ALLOWED = {"sources", "rss_feeds", "regions", "merchant_ids", "notify", "timezone", "reminder_time", "blocked_words", "source_intervals", "time_between_checks", "reminder_targets", "language", "token_ttl_days"}
SECRET_KEY = re.compile(r"password|secret|api[_-]?key|(?:access|api|bearer|install)[_-]?token|private[_-]?key|^token$", re.I)
SECRET_VALUE = re.compile(r"(?:sk-[A-Za-z0-9_-]{12,}|-----BEGIN .*PRIVATE KEY|Bearer\s+\S+|\b\d{6,}:[A-Za-z0-9_-]{20,})", re.I)


def refuse_secrets(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if SECRET_KEY.search(key):
                raise ValueError("Secrets cannot be saved here; use environment variables outside the repository")
            refuse_secrets(child)
    elif isinstance(value, list):
        for child in value:
            refuse_secrets(child)
    elif isinstance(value, str):
        if SECRET_VALUE.search(value) or re.search(r"https?://[^/@\s]+:[^/@\s]+@|[?&](?:token|key|password|secret)=|discord(?:app)?\.com/api/webhooks/|hooks\.slack\.com/services/", value, re.I):
            raise ValueError("Secret-like value refused; never paste tokens or passwords into this page or AI chat")


def public_settings(config):
    value = {key: deepcopy(config[key]) for key in ALLOWED if key in config}
    try:
        refuse_secrets(value)
        return value
    except ValueError:
        return {"warning": "Existing config includes sensitive values; edit it privately using environment references"}


def save_settings(config, payload, path, store=None):
    ensure_writable()
    if not isinstance(payload, dict) or set(payload) - ALLOWED:
        raise ValueError("Unknown browser setting")
    refuse_secrets(payload)
    previous = deepcopy(config)
    validated = validate_config({**config, **payload})
    destination = local_file(path)
    supplied = yaml.safe_load(destination.read_text()) if destination.exists() else {}
    supplied = {**(supplied or {}), **payload}
    refuse_secrets(supplied)
    temporary = confined_path(destination.parent, destination.name + ".tmp")
    temporary.write_text(yaml.safe_dump(supplied, allow_unicode=True, sort_keys=False), encoding="utf-8")
    temporary.replace(destination)
    config.update(validated)
    if store:
        if "language" in payload:
            store.set_preference("language", validated["language"])
        if "token_ttl_days" in payload:
            store.token_ttl_days = validated["token_ttl_days"]
        config_changed(store, previous, validated)
    return public_settings(validated)
