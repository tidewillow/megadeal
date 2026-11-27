"""Plain stdin/stdout feed reader, no curses/TTY dependency or browser launch."""

from hashlib import sha256
from pathlib import Path
import sys
import tomllib


def reader_config(path=None):
    path = Path(path) if path else Path.home() / ".config/megadeal/config.toml"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("cache_ttl_minutes = 10\npage_size = 10\n\n[source_counts]\n", encoding="utf-8")
    return tomllib.loads(path.read_text())


def filter_items(items, query="", source=None):
    return [row for row in items if (not source or row.get("source") == source)
            and query.casefold() in (row.get("title", "") + " " + row.get("summary", "")).casefold()]


def render_post(post, seen=False, width=80, ansi=True):
    colour = 31 + int(sha256(post.get("source", "").encode()).hexdigest()[:2], 16) % 6
    prefix = ("\033[2m" if seen else "") + f"\033[{colour}m" if ansi else ""
    reset = "\033[0m" if ansi else ""
    title = post.get("title", "").replace("\033", "")
    body = post.get("summary", "").replace("\033", "")
    source = post.get("source", "").replace("\033", "")
    return f"{prefix}{title}{reset}\n{body[:max(10, width - 25)]:<{max(10, width - 25)}} | {source} · score {post.get('score', '?')}\n{post.get('clean_url') or post.get('url', '')}"


def apply_command(state, command):
    result = dict(state)
    if command.startswith("/"):
        result.update(query=command[1:], page=0)
    elif command.startswith("f "):
        result.update(source=command[2:] or None, page=0)
    elif command == "m":
        result["page"] = result.get("page", 0) + 1
    elif command == "q":
        result["quit"] = True
    elif command == "y":
        result["copy_url"] = True
    return result


def run_reader(store, input_stream=None, output_stream=None, config_path=None):
    settings = reader_config(config_path)
    incoming, outgoing = input_stream or sys.stdin, output_stream or sys.stdout
    items = store.query("SELECT * FROM deals ORDER BY id DESC")
    seen = {row["deal_id"] for row in store.query("SELECT * FROM read_state")}
    state = {"page": 0, "query": "", "source": None}
    for command in [""] + list(incoming) if input_stream is not None else _commands(incoming):
        state = apply_command(state, command.strip())
        if state.get("quit"):
            break
        filtered = filter_items(items, state["query"], state["source"])
        start, size = state["page"] * settings.get("page_size", 10), settings.get("page_size", 10)
        selected = filtered[start:start + size]
        if state.pop("copy_url", False) and selected:
            outgoing.write((selected[0].get("clean_url") or selected[0]["url"]) + "\n")
        for item in selected:
            outgoing.write(render_post(item, item["id"] in seen) + "\n\n")
            seen.add(item["id"])
        outgoing.write("/search · f source · m more · y URL · q quit\n")


def _commands(incoming):
    yield ""
    yield from incoming
