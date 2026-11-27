# One bot per vertical, shared stack

The reusable shape is many opt-in channel bots over one Python/SQLite stack,
with posted-ID dedup from posts_archive and one setup shape per vertical. A
nine-bot deployment is a reference architecture, not nine running bots.
The external pattern uses Python 3.12, APScheduler and per-bot env files;
megadeal uses its existing interval loop and adds **no APScheduler dependency**.
No credentials belong in example env files. Only public permitted feeds or
manual imports are collection inputs. Sources needing keys stay opt-in.

Hourly checks and daily opt-in email are the low-noise shape. The new
`daily_digest_enabled` default is false; existing per-poll event digests remain
compatible. A digest schedule is an explicit deployment decision. ntfy,
Telegram and other adapters reuse the persistent outbox rather than reposting.
