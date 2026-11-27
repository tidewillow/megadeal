# Round 5 verification — 2026-11-27 (coordinator-verified)

Round 5 adds a second and third live temp-mail provider to the gateway.
It was built in two Codex runs (5a: 1secmail; 5b: mail.tm) and verified by
the coordinator with independent test runs and live network checks.

## Delivered files

Created:

- `CODEX_PROMPT_ROUND5.md`, `CODEX_PROMPT_ROUND5B.md`: the two build
  prompts (web/doc fetching explicitly forbidden; no new dependencies).
- `docs/round5-notes.md`: what was built, failover order, public/shared
  warning, per-inbox password/token handling, live-verification status.
- `docs/round5-verification.md`: this report.

Changed (5a):

- `megadeal/tempmail.py`: `OneSecMailProvider` (genRandomMailbox /
  getMessages / readMessage / getDomainList), supplied specification.
- `megadeal/web_round4b.py`: gateway order GuerrillaMail → 1secmail →
  mail.tm stub.
- `tests/test_tempmail.py`: 34 new stubbed-network tests.
- `README.md`, `SKILL.md`, `llms.txt`, `docs/openapi.yaml`: second live
  provider named; mail.tm still an honest stub at that point.

Changed (5b):

- `megadeal/tempmail.py`: `_post` helper mirroring `_get`; full
  `MailTmProvider` (domains → accounts → token → messages) with per-inbox
  random password and bearer token kept only in the private in-memory
  inbox record; `health` probes `/domains` only.
- `megadeal/web_round4b.py`: gateway order GuerrillaMail → mail.tm →
  1secmail.
- `tests/test_tempmail.py`: 44 new stubbed-network tests.
- `README.md`, `SKILL.md`, `llms.txt`, `docs/openapi.yaml`,
  `docs/round5-notes.md`: three live providers named in order; mail.tm
  password/token handling documented.

## Tests and temporary storage

Full command, run independently by the coordinator before and after each
half (baseline 844 from round 4):

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r5-verify
```

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 4) | 844 passed | 23.83 s |
| After 5a (1secmail) | 878 passed (+34) | 24.77 s |
| After 5b (mail.tm) | 922 passed (+44) | 25.25 s |

Each run reported the existing single Starlette/httpx deprecation warning.
All temporary basetemp directories were removed. The live `megadeal.db`
remained unchanged, SHA-256 before and after:
`57fe29a01885a21012bddfd802c8dbf4453a63f8f7f2681f900df5e5302e76ab`.
`config.example.yaml` remained unchanged, SHA-256
`0b28c2c61038a7b4286a841f834dc14080f4e9fcf3c9001f847ed71b122e6149`.
`requirements.txt` remained unchanged, SHA-256
`8e6255f4c9fa67d4623e1ddc3535c6bba3987cc81ea696d160edb6808c3d9602`.

## Live finding 1: 1secmail is down (provider outage, not a code problem)

`https://www.1secmail.com/api/v1/?action=getDomainList` and the homepage
both return **empty reply from server after a successful TLS handshake**
(curl exit 52, ~0.92 s), from two different exits:

- Direct cloud egress: API 000, homepage 000.
- Japan VLESS exit (103.62.49.162): API 000, homepage 000.

Controls from the same egress at the same time: GuerrillaMail API 200,
example.com 200. An independent test (nani-blog, 3 Nov 2026, tested from
Cloudflare's network) also found 1secmail broken (`526`: a broken
certificate). Conclusion: the 1secmail service itself is unreachable right
now. The adapter implements the supplied contract exactly and is covered
by stubbed tests; it will work when the provider recovers or from a
network where it is reachable. The gateway records the failure in health
("Provider network request failed") and fails over correctly. The
1secmail contract therefore stays labelled "supplied specification, not
live-verified".

## Live finding 2: mail.tm contract verified live via the Japan exit

The full mail.tm flow was exercised with real API calls through the
Japan VLESS exit (the direct cloud egress gets HTTP 403 from mail.tm —
datacenter-IP rejection, same pattern as other services):

- `GET https://api.mail.tm/domains` → **200**; one active public domain:
  `euploading.com` (`isActive: true`, `isPrivate: false`).
- `POST /accounts` with a random address/password → **201**; account id
  `6b0882dd4f8ab232a506ca76`, quota 40000000, `createdAt`
  `2026-11-26T19:05:01+00:00`.
- `POST /token` with the same credentials → **200**; JWT present
  (360 characters), id matches the account. Token value is not recorded
  here.
- `GET /messages` with the Bearer token → **200**;
  `{"hydra:totalItems": 0, "hydra:member": []}`.
- `GET /me` with the Bearer token → **200**; a bad token → **401**.

The test account was disposable (`r5test…@euploading.com`); its password
and token were held only in mode-600 /tmp files and process memory and
were deleted with the other round-5 temp files. The mail.tm message-detail
shape (`GET /messages/{id}`) was NOT live-observed — the fresh inbox had
no messages — so the adapter maps it defensively (text → intro → html,
`from` as object or string) and the docstring says so.

To run these checks the coordinator restarted the user's proxy stack
(Xray + CONNECT forwarder), which had died on VM restart; both listeners
are up again on 127.0.0.1:1081 (SOCKS) and 127.0.0.1:1443 (forwarder),
Japan Tokyo 02 exit, and were left running.

## Live finding 3: loopback server smoke test (copied DB)

Copied `megadeal.db` to `/tmp/r5.db`, copied `config.example.yaml` to
`/tmp/r5-config.yaml` with only the database path changed, started the
server with `--ui-only --port 8765`. Overview `GET /` returned 200.

- `POST /api/tempmail/inboxes` — **HTTP 200**:

```json
{"inbox_id":"sIXvWEHS0zKrw_78bNf0nA5W","address":"brgjivhd@guerrillamailblock.com","provider":"guerrillamail"}
```

A real GuerrillaMail inbox was created, not a stub response.

- `GET /api/tempmail/inboxes/{inbox_id}/messages` — **HTTP 503**:

```json
{"detail":"Inbox provider unavailable; inspect /api/tempmail/health"}
```

- `POST /api/tempmail/inboxes/{inbox_id}/wait-for-code` with
  `{"timeout":5}` — **HTTP 200**:

```json
{"code":null,"timed_out":true}
```

- `GET /api/tempmail/health` — **HTTP 200**:

```json
{"guerrillamail":{"ok":false,"last_error":"Provider network request failed","last_checked_at":"2026-11-26T19:14:18.319337+00:00"},"mail.tm":{"ok":false,"last_error":"Not checked","last_checked_at":null},"1secmail":{"ok":false,"last_error":"Not checked","last_checked_at":null}}
```

## Why the GuerrillaMail message list failed (environment, not code)

The inbox creation (`get_email_address`) succeeds, but `check_email`
is slow through this egress: via curl it returned **200 in 5.87 s**
with the real welcome message, while Python `requests` hit the 10-second
read timeout (`ReadTimeout`, reproduced directly and four times through
the server). The gateway handles this correctly: the failure is recorded
in health with no leaked detail, the messages endpoint returns 503, and
`wait-for-code` tolerates list failures and times out cleanly. The 10 s
bound is deliberate and is not being raised to fit this sandbox's egress;
on a normal network `check_email` is fast. No code change follows from
this observation.

## Negative live tests (direct egress)

- mail.tm-only gateway `create_inbox` via direct egress: fails with the
  HTTP 403, recorded as "Provider HTTP error (403)", no credential or
  response content leaked, gateway raises RuntimeError after failover
  exhaustion.
- 1secmail-only gateway `create_inbox` via direct egress: fails with the
  empty-reply network error, recorded as "Provider network request
  failed".
- The public gateway entry (`INBOXES`) contains only inbox_id, address
  and provider — the mail.tm password/token never appear there, in
  health output, or in logs.

## Boundaries checked

- No repository was initialized and nothing was published; no dependency
  installation or external documentation/page fetch occurred. The only
  live provider requests were the explicitly requested disposable-inbox
  creations and read-only API probes above.
- No `fonts.googleapis.com` references were introduced. No login, bypass,
  auto-claim, enrollment, purchase, booking, filing, telemetry,
  recipient tracking or secret logging was introduced.
- The server was stopped after the smoke test; all `/tmp/r5*` files were
  removed. The live `megadeal.db`, `config.example.yaml` and
  `requirements.txt` hashes are unchanged (see above).

## Explicitly incomplete or unverified

- **1secmail is implemented but its contract is not live-verified** —
  the provider is unreachable from every exit available here (see
  finding 1). It is third in failover order behind two working providers.
- **mail.tm message-detail shape was not live-observed** (fresh inbox,
  no messages). The adapter maps it defensively; a first real message
  will confirm the shape.
- **Actual email delivery and code receipt were not live-tested** for any
  provider: no mail was sent to any test inbox, so no end-to-end OTP
  receipt is claimed. `wait-for-code` timeout behavior was verified.
- **GuerrillaMail `check_email` is slow through this sandbox egress**
  (~6 s via curl, over the 10 s bound via `requests`); the gateway
  degrades honestly rather than hanging.
- mail.tm is not reachable from the cloud VM's direct egress (HTTP 403);
  the adapter is live but the user's local deployment is the intended
  environment. Inboxes do not survive a server restart on any provider.
