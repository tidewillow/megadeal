"""Versioned tracking removal; never resolve or fetch a URL to clean it."""

from pathlib import Path
from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import yaml

from .utils import safe_url, local_file


def rules_signature(path=None):
    path = local_file(path or Path(__file__).parent / "data/link_rules.yaml")
    metadata = path.stat()
    return str(path), metadata.st_mtime_ns, metadata.st_size, metadata.st_ino


@lru_cache(maxsize=16)
def _read_rules(signature):
    return yaml.safe_load(Path(signature[0]).read_text(encoding="utf-8"))


def load_rules(path=None):
    return _read_rules(rules_signature(path))


def is_tracker_param(name, rules):
    name = name.casefold()
    return any(name.startswith("utm_") if item.casefold() == "utm_*" else name == item.casefold()
               for item in rules.get("tracker_params", []))


def clean_url(url, rules=None):
    if not safe_url(url):
        return ""
    rules = load_rules() if rules is None else rules
    parsed = urlsplit(url)
    kept = {param.casefold() for domain, params in rules.get("domain_exceptions", {}).items()
            if parsed.hostname == domain or parsed.hostname.endswith("." + domain) for param in params}
    query = [(key, value) for key, value in parse_qsl(parsed.query, keep_blank_values=True)
             if key.casefold() in kept or not is_tracker_param(key, rules)]
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(query), ""))
