# Round 4 Batch B verification — 2026-11-26

## Delivered files

Created:

- `megadeal/tempmail.py`: injected-session GuerrillaMail gateway, explicit
  mail.tm unsupported-auth adapter, offline StubProvider, sanitization,
  ordered failover, bounded code polling and cached provider health.
- `megadeal/price_claims.py`: purchase records, comparable-price checks,
  purchase-date deadlines, manual evidence drafts and recorded outcomes.
- `megadeal/web_round4b.py`: mail/claim API, `/price-protection` dashboard,
  local same-origin action guards and explicit manual price-history imports.
- `tests/test_tempmail.py`, `tests/test_price_claims.py`: stubbed-network
  provider contracts, timeout/failover/sanitization, manual-only claims,
  idempotence, additive migration, route and read-only boundaries.
- `docs/round4b-verification.md`: this report.

Changed:

- `megadeal/web.py`: additive route installer and navigation link.
- `megadeal/batch_c_schema.py`: additive currency/window columns, with legacy
  rows preserved; no table rebuild.
- `megadeal/ledger.py`: existing price-protection entry point delegates to the
  full monitor-only implementation.
- `tests/test_ledger.py`: legacy SQL insert now names its columns and currency
  for the extended table; existing savings assertion remains intact.
- `docs/openapi.yaml`: nine new API paths and the manual POST operation on
  the existing history path. No duplicate keys across the three API documents.
- `README.md`, `docs/round4-notes.md`, `SKILL.md`, `llms.txt`: usage, honest
  limitations, built-item pointers, token flow and agent/API discovery.

Batch A's extension, verdict, coupon and voucher implementations were retained.
The strict OpenAPI test and both API supplements were not weakened or changed.

## Tests and temporary storage

Full command, before changes and again after the final code change:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-pytest-tmp
```

| Run | Result | Duration | `du -sh` before cleanup | `du -sb` apparent bytes | After cleanup |
| --- | --- | --- | --- | --- | --- |
| Baseline | 796 passed | 56.93 s | 16M | 15,915,294 | Directory absent, 0 bytes |
| First full implementation run | 844 passed | 61.89 s | 16M | 15,917,140 | Directory removed before final run |
| Final full run | 844 passed | 61.81 s | 16M | 15,917,140 | Directory absent, 0 bytes |

Focused mail/claims/legacy-ledger run: **68 passed in 9.92 s**. Its temporary
directory was also removed. All network-dependent tests used fake sessions;
the shared autouse network prohibition remains in place. There are 48 more
collected tests than the baseline. Each run reported the existing single
Starlette/httpx deprecation warning; no dependency was installed to suppress it.

The existing shared `store` fixture is still `:memory:`. `file_store` remains
the opt-in fixture for tests reopening SQLite files. The earlier approximately
153 MB before / 14 MB after fixture-change figures are historical project
measurements, not newly reproduced here. This batch's independent before/after
measurements are the **16M / 16M** values above; the old disk-heavy fixture was
not restored just to reproduce its previous footprint.

Cleanup used `rm -rf /tmp/megadeal-pytest-tmp`, followed by an absence check.

## Copied-database loopback smoke test

Copied `megadeal.db` to `/tmp/r4b.db`, copied `config.example.yaml` to
`/tmp/r4b-config.yaml`, and changed only the copy's database setting to
`/tmp/r4b.db`. Started the requested server in the background:

```sh
nohup .venv/bin/python -m megadeal --config /tmp/r4b-config.yaml --ui-only --port 8765 >/tmp/r4b-server.log 2>&1 &
echo $! > /tmp/r4b-server.pid
```

The sandbox initially refused the loopback bind. The authorized rerun outside
the sandbox bound to 127.0.0.1 successfully. A bounded readiness loop preceded
the curl requests. Each request used `curl --max-time 35 -sS -w '\n%{http_code}'`;
POST JSON used `Content-Type: application/json`. The token stayed in process
memory, not a file, URL or log. Its plaintext is redacted below; the remaining
JSON response bodies are reproduced as returned, compacted onto single lines.
No provider session capability was returned or recorded.

Selected the actual copied-database URL with:

```sh
sqlite3 /tmp/r4b.db 'SELECT id,url FROM deals LIMIT 1'
```

Result: `1|https://www.v2ex.com/t/1260142`.
Purchase and price numbers below are **synthetic smoke-test data in the copy**,
not a real receipt, live merchant offer, refund or savings claim.

### Extension token issuance

`POST /api/extension/tokens` — **HTTP 200**:

```json
{"token":"<redacted; held only in process memory>","shown_once":true,"label":"browser extension"}
```

### Stored verdict, using that bearer token

`GET /api/verdict?url=https://www.v2ex.com/t/1260142` — **HTTP 200**:

```json
{"url":"https://www.v2ex.com/t/1260142","matched":true,"verdict":"genuinely_free","score":90,"score_breakdown":{"score":90,"components":[{"name":"base","points":40,"detail":"Base score for every valid deal"},{"name":"method","points":30,"detail":"Acquisition method: free"},{"name":"category","points":10,"detail":"Category: ai"},{"name":"recency","points":10,"detail":"Publication: 2026-11-26T13:56:52+00:00; assessed at 2026-11-26T14:56:14.952762+00:00"},{"name":"title_signal","points":0,"detail":"One bonus for any digit, currency signal, percent sign or 折 in title"},{"name":"long_title_penalty","points":0,"detail":"Title length 27; penalty above 80"}],"source":"rules","price_rules":[]},"fraud_score":null,"evidence":"","verified_at":null,"last_checked":null,"honest_labels":{"official_page_seen":false,"tested_at_checkout":false,"community_reported":false},"price":null,"currency":null,"stale":false}
```

This is a stored classification, not a newly verified offer. Verification dates
are null and all explicit honest-evidence labels are false.

### Purchase record

`POST /api/price-protection` with
`{"deal_id":1,"purchase_price":100,"purchased_at":"2026-11-25T00:00:00Z","currency":"USD"}`
— **HTTP 200**:

```json
{"deal_id":1,"purchase_price":100.0,"purchased_at":"2026-11-25T00:00:00+00:00","current_price":null,"drop_detected_at":null,"claim_status":"watching","currency":"USD","claim_deadline_days":30}
```

### Manual lower-price observation

`POST /api/deals/1/history` with
`{"amount":75,"currency":"USD","kind":"price","source":"Round 4 Batch B smoke test (synthetic)"}`
— **HTTP 200**:

```json
{"id":25,"deal_id":1,"amount":75.0,"currency":"USD","kind":"price","observed_at":"2026-11-26T18:38:18.239391+00:00","source":"manual import: Round 4 Batch B smoke test (synthetic)"}
```

### Monitor check

`POST /api/price-protection/check` — **HTTP 200**:

```json
[{"deal_id":1,"purchase_price":100.0,"current_price":75.0,"difference":25.0,"currency":"USD","manual_review":true}]
```

### Manual draft

`GET /api/price-protection/1/draft` — **HTTP 200**:

```json
{"deal_id":1,"title":"Gemini 白嫖的 Pro 也能用 Carbon 了","purchase_price":100.0,"current_price":75.0,"difference":25.0,"currency":"USD","evidence":[{"amount":75.0,"observed_at":"2026-11-26T18:38:18.239391+00:00","source":"manual import: Round 4 Batch B smoke test (synthetic)","currency":"USD"}],"deadline":"2026-12-25T00:00:00+00:00","deadline_passed":false,"review":"MANUAL-REVIEW: confirm merchant eligibility, dates and evidence yourself.","steps":["1. Open the merchant's price-protection / price-match page yourself.","2. Submit the purchase receipt and the current lower price as evidence.","3. Keep the claim reference; never share account credentials."],"manual_only":true,"auto_filed":false}
```

The deadline is November 25 plus 30 days, not November 26 plus 30 days.

### Disposable inbox creation

`POST /api/tempmail/inboxes` — **HTTP 200**:

```json
{"inbox_id":"1IIVcxLZY5-QG-RXj5_5VQjZ","address":"kjyosyus@guerrillamailblock.com","provider":"guerrillamail"}
```

This was a real public API inbox creation, not an offline stub response.
No message was sent to it, no live delivery/code receipt was tested, and no
merchant/account action followed. The local registry was lost on shutdown.

### Cached provider health

`GET /api/tempmail/health` — **HTTP 200**:

```json
{"guerrillamail":{"ok":true,"last_error":"","last_checked_at":"2026-11-26T18:38:19.723984+00:00"},"mail.tm":{"ok":false,"last_error":"Not checked","last_checked_at":null}}
```

GuerrillaMail succeeded on the first attempt, so failover did not attempt
mail.tm. Failed-provider failover and redacted error health were verified with
stubbed network tests, not invented live failure results.

### Revoke and confirm rejection

`POST /api/extension/tokens/revoke` with the issued token — **HTTP 200**:

```json
{"revoked":true}
```

`GET /api/extension/token-status` using that same bearer — **HTTP 401**:

```json
{"valid":false,"detail":"token revoked"}
```

`GET /api/verdict?url=https://www.v2ex.com/t/1260142` using the revoked bearer
— **HTTP 401**:

```json
{"detail":"token revoked"}
```

The shell exit trap ran `kill "$(cat /tmp/r4b-server.pid)"`. The server log
confirmed application shutdown and `Finished server process [20841]`.

## Boundaries checked

- No repository was initialized and nothing was published. `git status` before
  work and `git rev-parse --is-inside-work-tree` afterwards both reported
  **not a git repository**. The sandbox exposes an empty read-only `.git`
  directory mask; it is not an initialized repository and was not modified.
- No dependency installation or external documentation/page fetch occurred.
  The only live provider request in the smoke run was the explicitly requested
  disposable-inbox creation against the supplied GuerrillaMail API contract.
- `requirements.txt` remained unchanged, SHA-256:
  `8e6255f4c9fa67d4623e1ddc3535c6bba3987cc81ea696d160edb6808c3d9602`.
- `config.example.yaml` remained unchanged, including `auto_claim: false`,
  SHA-256 `0b28c2c61038a7b4286a841f834dc14080f4e9fcf3c9001f847ed71b122e6149`.
- The live `megadeal.db` remained unchanged, SHA-256 before and after:
  `57fe29a01885a21012bddfd802c8dbf4453a63f8f7f2681f900df5e5302e76ab`.
- No `fonts.googleapis.com` references were found in shipped Python,
  JavaScript, HTML, JSON or CSS under `megadeal/` and `extension/`.
  Font try-on still loads Fontsource via jsDelivr only on explicit request.
- No login, bypass, auto-claim, enrollment, purchase, booking, filing,
  telemetry, recipient tracking or secret logging was introduced.

## Explicitly incomplete or unverified

**mail.tm is an explicit NotImplementedError adapter for inbox creation and
message reads.** The allowed endpoint list omits the bearer-token bootstrap
needed to access an account's messages. The supplied specification expressly
permits such a reasoned stub rather than inventing endpoints. Consequently
this batch has one functional live-provider adapter, one clearly unsupported
live-provider adapter, and the functional offline StubProvider; it does not
claim two fully operational live providers. No unusable mail.tm account or
password is created. A complete future adapter must keep any generated
per-inbox password solely in memory and needs an explicitly specified auth
contract first.

Actual email delivery/code receipt, mail.tm operation, browser extension
end-to-end behavior, and merchant claim eligibility were not live-tested.
There is no automated account operation; every claim draft requires the user's
manual review and submission. Past deadlines remain visible rather than being
silently moved forward or treated as confirmed merchant eligibility.
