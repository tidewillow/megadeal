# Notification delivery proof (round 12)

`scripts/notify_proof.py` has two modes. The offline mode runs here; the live
mode is run by the coordinator on a machine with egress, because this VM's
pinned transport cannot reach ntfy.sh (fake `198.18.x` DNS answers and a 403
from the egress proxy for ntfy.sh).

## What is proven

- **ntfy delivery (live, coordinator run — DONE 2026-11-27 09:00 CST):**
  `--live-ntfy` sends one message
  through the real production `NtfyChannel` to a random public topic
  (`megadeal-r12-<hex>`) on `https://ntfy.sh`, then polls that topic's JSON API
  and confirms the exact message id and title arrived. The request the notifier
  builds (URL, `Title`/`Priority`/`Tags` headers, body) is sent unchanged; only
  the socket transport is supplied by the proof script, via the documented
  `fetch_public(fetcher=...)` seam. Without a working SOCKS5 route
  (`MEGADEAL_PROOF_SOCKS=host:port`) the mode fails loudly and never claims
  delivery. Coordinator run, verbatim: sent topic
  `megadeal-r12-f58ff547d648388b`, message id `GzKe5KgLw7FQ` in 1130 ms;
  poll-back confirmed the same id, title and message. Route: the operator's
  US San Jose 01 VLESS node (exit 207.32.218.89) via local SOCKS
  127.0.0.1:1081, because the VM's egress proxy 403s ntfy.sh and the Japan
  node's TLS handshake to ntfy.sh times out. Full evidence in
  `docs/round12-verification.md`.
- **Outbox retry (offline, `--outbox`):** a real loopback HTTP server fails with
  HTTP 500, then still 500, then recovers to 200. The real `NotifyRouter`,
  `NtfyChannel`, `enqueue` and `flush_outbox` run against a temporary Store. The
  outbox row goes `pending` (attempts=1) -> `pending` (attempts=2) -> `sent`,
  the immediate second flush is correctly gated by `next_retry_at`, the script
  really waits out the production backoff (60 * 2**attempts, ~120 s then
  ~240 s), and a `deliveries` row exists for the deal/channel once sent. The
  loopback server records every request so the channel's exact headers and body
  are shown.

The offline mode injects the socket transport (`megadeal.notify.fetch_public`
is wrapped to POST via `requests`) because loopback is rejected by the app's
public-URL validation by design. That is the same injected-transport pattern
the round 11 soak used: transport is injected; enqueue, flush, backoff and
deliveries are real code.

## What is NOT proven

- **Telegram** delivery: needs a real bot token and chat id. Not exercised.
- **Bark** delivery: needs a real server URL and device key. Not exercised.
- **Apprise** targets: not exercised.
- Any quiet-hours suppression or per-event routing beyond the single `proof`
  event used in the offline mode.

None of these should be described as delivered until the operator runs them
with their own channel credentials.
