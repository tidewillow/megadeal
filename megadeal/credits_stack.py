"""Local manifests → catalog-backed credits. Never invent a provider's offer."""

import json
from pathlib import Path
import re
import tomllib
from .utils import confined_path, local_file

PROVIDERS = {"boto3": "aws", "botocore": "aws", "google-cloud-storage": "google cloud",
             "google-cloud-aiplatform": "google cloud", "@google-cloud/storage": "google cloud",
             "azure-core": "azure", "@azure/identity": "azure", "openai": "openai",
             "anthropic": "anthropic", "supabase": "supabase", "@supabase/supabase-js": "supabase",
             "cloudflare": "cloudflare", "vercel": "vercel", "resend": "resend"}


def read_stack(path):
    root = Path(path)
    files = [local_file(root)] if root.is_file() else [confined_path(root, name) for name in (
        "requirements.txt", "package.json", "pyproject.toml", "go.mod", "Gemfile", "Cargo.toml")]
    deps = set()
    for file in files:
        if not file.is_file():
            continue
        text = file.read_text(encoding="utf-8")
        if file.name == "package.json":
            value = json.loads(text)
            for section in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
                deps.update(value.get(section, {}))
        elif file.name in {"pyproject.toml", "Cargo.toml"}:
            value = tomllib.loads(text)
            if file.name == "Cargo.toml":
                for key in ("dependencies", "dev-dependencies", "build-dependencies"):
                    deps.update(value.get(key, {}))
            else:
                deps.update(re.split(r"[\s\[<>=!~;]", row)[0] for row in value.get("project", {}).get("dependencies", []))
                for rows in value.get("project", {}).get("optional-dependencies", {}).values():
                    deps.update(re.split(r"[\s\[<>=!~;]", row)[0] for row in rows)
                deps.update(key for key in value.get("tool", {}).get("poetry", {}).get("dependencies", {}) if key != "python")
        elif file.name == "Gemfile":
            deps.update(re.findall(r'^\s*gem\s+[\'"]([^\'"]+)', text, re.M))
        elif file.name == "go.mod":
            deps.update(re.findall(r'^\s*(?:require\s+)?([\w.-]+\.[\w./-]+)\s+v[\w.+-]+', text, re.M))
        else:
            for line in text.splitlines():
                line = line.split("#", 1)[0].strip()
                if line and not line.startswith(("-", "http:", "https:", "git+")):
                    deps.add(re.split(r"[\s\[<>=!~;]", line)[0])
    return sorted(deps)


def credits_for_stack(deps, catalog=None):
    if catalog is None:
        from .catalog import load_catalog

        catalog = load_catalog()
    result = []
    for dependency in deps:
        provider = PROVIDERS.get(dependency.casefold(), dependency.casefold())
        matches = [entry for entry in catalog if entry.get("name", "").casefold() == provider
                   and entry.get("free_status") in {"free", "freemium", "trial"}
                   and entry.get("status") != "deprecated"]
        result.append({"dependency": dependency, "provider": provider,
                       "status": "catalog entry" if matches else "no catalog entry",
                       "offers": [{key: entry.get(key) for key in (
                           "name", "url", "free_limit", "terms", "quota", "verified", "status", "verification_scope")}
                                  for entry in matches]})
    return result


def watch_manifests(store, path):
    """Prepare watches only; explicit watch consent remains required."""
    from .watches import validate_watch

    return [validate_watch(store, {"name": row["provider"], "keywords": [row["provider"]]})
            for row in credits_for_stack(read_stack(path)) if row["offers"]]
