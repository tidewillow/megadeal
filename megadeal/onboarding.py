"""Persistent guided-tour progress and test-before-use configuration state."""

import json

STEPS = ("follow_sources", "quotes", "ai_setup", "first_analysis")


def tour_progress(store):
    complete = json.loads(store.get_preference("tour_complete", "[]"))
    return {"completed": complete, "next_step": next((step for step in STEPS if step not in complete), None)}


def complete_step(store, step):
    progress = tour_progress(store)
    if step != progress["next_step"]:
        raise ValueError("Required tour steps cannot be skipped")
    store.set_preference("tour_complete", json.dumps(progress["completed"] + [step]))
    return tour_progress(store)


def config_changed(store, old, new):
    changed = any(old.get(key) != new.get(key) for key in ("llm", "notify", "reminder_targets"))
    if changed:
        store.set_preference("config_test_required", "1")
    return changed


def checklist_progress(store, config):
    """Reconcile persisted progress with real conditions, never click events."""
    from .notify import reminder_router
    from .readonly import is_read_only

    progress = {"sources": bool(store.list_sources()),
                "claimed": bool(store.query("SELECT 1 FROM deals WHERE claimed=1 LIMIT 1")),
                "notifications": bool(reminder_router(config, store).channels)}
    encoded = json.dumps(progress, sort_keys=True)
    if not is_read_only() and store.get_preference("onboarding_checklist") != encoded:
        store.set_preference("onboarding_checklist", encoded)
    return progress
