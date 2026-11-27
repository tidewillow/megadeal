"""Local command registry; admin changes require an authorized local caller.

No chat bot network/authentication is implied. Deploying one must authenticate
the caller before invoking this registry. No keys are accepted in chat config.
"""

import json


def view_config(store, **kwargs):
    return json.loads(store.get_preference("chat_config", "{}"))


def set_config(store, key, value, **kwargs):
    from .settings import refuse_secrets

    refuse_secrets({key: value})
    current = view_config(store)
    current[key] = value
    store.set_preference("chat_config", json.dumps(current))
    return current


def registry_command(store, registry, operation="LIST", value=None, **kwargs):
    if registry not in {"channels", "emails", "admins", "whitelist"}:
        raise ValueError("Unknown registry")
    items = json.loads(store.get_preference("chat:" + registry, "[]"))
    if operation == "ADD" and value not in items:
        items.append(value)
    elif operation == "REMOVE" and value in items:
        items.remove(value)
    elif operation != "LIST":
        raise ValueError("Expected ADD/REMOVE/LIST")
    store.set_preference("chat:" + registry, json.dumps(items))
    return items


def get_logs(store, **kwargs):
    return store.query("SELECT * FROM dispositions ORDER BY id DESC LIMIT 50")


def _registry(name):
    return lambda store, **options: registry_command(store, name, **options)


COMMANDS = {"/view_config": view_config, "/set_config": set_config, "/get_logs": get_logs,
            **{"/" + name: _registry(name) for name in ("channels", "emails", "admins", "whitelist")}}


def _alert_handler(name):
    def handle(store, **options):
        from . import needs

        return getattr(needs, name)(store, **options)
    return handle


COMMANDS.update({"/view_alerts": _alert_handler("view_alerts"), "/cancel_alert": _alert_handler("cancel_alert")})


def execute(store, command, authorized=False, **options):
    if not authorized:
        raise PermissionError("Local authorized caller required")
    if command not in COMMANDS:
        raise ValueError("Unknown command")
    return COMMANDS[command](store, **options)
