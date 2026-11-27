"""Local setup diagnostics. No network requests unless a probe is injected."""

from importlib.util import find_spec


def doctor(config, store, probe=None):
    from .config import validate_config

    checks = []
    try:
        validate_config(config)
        checks.append({"subsystem": "config", "ok": True, "fix": None})
    except ValueError:
        checks.append({"subsystem": "config", "ok": False, "fix": "Validate config.yaml against config.example.yaml"})
    try:
        store.query("SELECT 1")
        checks.append({"subsystem": "database", "ok": True, "fix": None})
    except Exception:
        checks.append({"subsystem": "database", "ok": False, "fix": "Check database path permissions; keep it private"})
    sources = store.list_sources()
    checks.append({"subsystem": "sources", "ok": bool(sources) and all(row.get("last_ok") and not row.get("last_error") for row in sources if row["enabled"]),
                   "fix": "Run --probe SOURCE for an explicit public-source network check"})
    targets = config.get("notify", {}).get("targets", []) or config.get("reminder_targets", {})
    checks.append({"subsystem": "notifications", "ok": bool(targets), "fix": "Configure env-referenced targets, then run --test-notify"})
    checks.append({"subsystem": "mcp", "ok": find_spec("megadeal.mcp_server") is not None, "fix": "Use --mcp if installed"})
    if probe:
        checks.append({"subsystem": "configured_test", "ok": bool(probe()), "fix": "Correct the configured model/channel and test again"})
    passed = all(row["ok"] for row in checks)
    if passed:
        store.set_preference("config_test_required", "0")
    return {"ok": passed, "checks": checks, "readiness": "Not production-tested end to end with real purchases; no purchase automation exists"}
