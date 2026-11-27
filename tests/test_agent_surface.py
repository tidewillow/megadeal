import json
from pathlib import Path
import re

import yaml

from megadeal.web import create_app

ROOT = Path(__file__).resolve().parent.parent


def test_agent_artifacts_exist_and_parse():
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert "consent" in skill and "validate_watch" in skill and "report_outcome" in skill
    assert "/api/watches" in (ROOT / "llms.txt").read_text(encoding="utf-8")
    discovery = json.loads((ROOT / "docs/discovery.json").read_text(encoding="utf-8"))
    assert discovery["mcp"]["transport"] == "stdio"
    assert discovery["rest_base"] == "/api"
    assert "unknown" in (ROOT / "docs/token-economics.md").read_text(encoding="utf-8").lower()


def test_handwritten_openapi_matches_every_api_route(config, store):
    spec = yaml.safe_load((ROOT / "docs/openapi.yaml").read_text(encoding="utf-8"))
    supplement = yaml.safe_load((ROOT / "docs/openapi-batch-b.yaml").read_text(encoding="utf-8"))
    assert not spec["paths"].keys() & supplement["paths"].keys()
    spec["paths"].update(supplement["paths"])
    batch_c = yaml.safe_load((ROOT / "docs/openapi-batch-c.yaml").read_text(encoding="utf-8"))
    assert not spec["paths"].keys() & batch_c["paths"].keys()
    spec["paths"].update({path: entry for path, entry in batch_c["paths"].items() if path.startswith("/api/")})
    assert spec["openapi"].startswith("3.0.")
    routes = {(re.sub(r"\{([^}:]+):[^}]+\}", r"{\1}", route.path), method.lower())
              for route in create_app(config, store).routes if route.path.startswith("/api/") for method in route.methods}
    documented = {(path, method) for path, entry in spec["paths"].items() for method in entry if method in {"get", "post", "delete"}}
    assert documented == routes
