import json

import pytest

from megadeal.font_tryon import MAX_SNAPSHOTS, SNAPSHOT_VERSION, TRYON_JS, export_decision, fontsource_css_url, ordered_rules, snapshot, tryon_panel
from megadeal.verticals import load_seed
from megadeal.i18n import LANG


def state():
    return {"family": "Inter", "weight": 400, "size": 18, "provider": "Fontsource", "rules": [{"selector": ".first", "enabled": True}, {"selector": ".last", "enabled": True}, {"selector": ".disabled", "enabled": False}]}


def test_fontsource_url_and_legacy_provider_mapping():
    # Privacy-first preview (Round 4): Fontsource CDN, never Google Fonts.
    assert fontsource_css_url("Source Sans 3", 700) == "https://cdn.jsdelivr.net/fontsource/css/source-sans-3@latest/700.css"
    assert "cdn.jsdelivr.net/fontsource" in export_decision(state())
    assert "fonts.googleapis.com" not in export_decision(state())
    # A legacy "Google Fonts" provider value from old presets still maps to
    # Fontsource and never emits a Google Fonts URL.
    legacy = export_decision({**state(), "provider": "Google Fonts"})
    assert "cdn.jsdelivr.net/fontsource" in legacy and "fonts.googleapis.com" not in legacy


def test_css_tailwind_prompt_and_rule_priority():
    css = export_decision(state())
    assert "@import" in css and "font-weight: 400" in css
    assert css.index(".last") < css.index(".first") and ".disabled" not in css
    assert "@theme" in export_decision(state(), "tailwind")
    assert "clean seam" in export_decision(state(), "prompt")
    assert ordered_rules(state()["rules"])[0]["selector"] == ".first"
    assert "@font-face" in export_decision({**state(), "custom_url": "/fonts/own.woff2"})
    assert "font-variation-settings" in css and "@layer megadeal-font-" in css
    assert '"ss01" 1' in export_decision({**state(), "features": "ss01 1"})


def test_versioned_preset_eighty_snapshots_and_localstorage_shape():
    history = []
    for index in range(90):
        history = snapshot({"size": index}, history)
    assert len(history) == MAX_SNAPSHOTS and history[0]["version"] == SNAPSHOT_VERSION
    assert json.loads(export_decision(state(), "preset"))["version"] == 1
    assert "localStorage.setItem" in TRYON_JS and "localStorage.getItem" in TRYON_JS
    language_token = LANG.set("en")
    try:
        page = tryon_panel(load_seed("free-fonts"))
    finally:
        LANG.reset(language_token)
    assert "Undo" in page and "Redo" in page and 'type="range"' in page and 'step="' in page
    # Privacy-first preview: no Google Fonts URL anywhere in the shipped page.
    assert "fonts.googleapis.com" not in page and "fonts.gstatic.com" not in page
    assert "cdn.jsdelivr.net/fontsource" in page
    assert "Fontsource" in page


def test_unsafe_css_rejected():
    with pytest.raises(ValueError):
        export_decision({**state(), "family": "bad; color:red"})
