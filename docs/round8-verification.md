# Round 8 verification — 2026-11-27 (coordinator-verified)

Round 8 makes megadeal usable by its actual user — a Chinese speaker on
an iPhone — and closes the round 7 residual risks that can honestly be
closed: a full zh-CN interface with an English toggle, mobile-responsive
dashboard polish verified in a real headless-Chromium mobile viewport,
DNS-rebinding IP pinning, and expiring bearer tokens.

It was built in one Codex run (~39 min, 2.26M tokens) whose connection
dropped before the final standalone results could be retrieved or the
notes' verification section filled in. The work on disk was complete;
the coordinator verified the round independently with a full test run,
three standalone driver runs, live TestClient spot-checks, a code review
of the pinning transport, and hash checks on the live DB. One orphaned
mobile-E2E app server + Chromium from the interrupted run were still
holding ports 8765/9222 (temp fixtures only); the coordinator stopped
them before re-running.

## Delivered files

Created:

- `CODEX_PROMPT_ROUND8.md`: the build prompt (web/doc fetching explicitly
  forbidden; no new dependencies).
- `megadeal/i18n.py`: bilingual `STRINGS` table (`en`/`zh`), pure
  `resolve_lang` (query > cookie > weighted `Accept-Language` > default
  zh), context-var language threading, verdict-reason templates.
- `megadeal/pinned_http.py`: `PinnedAdapter` / `resolve_public` — the
  DNS-pinning transport for `fetch_public`.
- `extension/README.zh-CN.md`: Chinese extension guide, served at
  `/extension/README.zh-CN.md`.
- `scripts/mobile_e2e.py`: stdlib-CDP mobile harness importing the
  round 6 E2E helpers; emulates 390×844, DPR 3, mobile.
- `tests/test_i18n.py` (49 tests), `tests/test_mobile_e2e.py`,
  `tests/test_fetch_pinning.py`, `tests/test_tokens.py`: new tests.
- `docs/round8-notes.md`: per-task evidence, residual-risks table, and
  the coordinator-filled final verification section.
- `docs/round8-verification.md`: this report.

Changed:

- `megadeal/web.py`, `web2.py`, `web_c.py`, `web_round4b.py`,
  `web_verticals.py`: all rendered strings go through the i18n table;
  `_page` emits `<html lang="zh-CN">` / `<html lang="en">` and a
  中文／English toggle that preserves path and filters; the `?lang=`
  choice sets a persistent HttpOnly SameSite `megadeal_lang` cookie;
  mobile CSS (`@media (max-width: 640px)`: stacked controls, 44px
  touch heights, one-column cards and definition lists, labelled deal
  cards via `data-label`); JS button/error strings localized.
- `megadeal/fake.py`, `megadeal/effort.py`: verdict reasons and
  friction text render per language with numbers intact.
- `megadeal/digest.py`, `megadeal/notify.py`, `megadeal/trials.py`:
  digest section titles, trial reminders and test notifications follow
  the stored `language` setting (default zh).
- `megadeal/public_http.py`: `fetch_public` mounts the pinned adapter
  per hop; docstring updated (rebinding is no longer a documented
  limitation).
- `megadeal/tokens.py`, `megadeal/config.py`,
  `megadeal/batch_c_schema.py`: additive migration adds nullable
  `api_tokens.expires_at`; new tokens default to 90 days
  (`token_ttl_days`, configurable, max 36500); legacy NULL-expiry rows
  are grandfathered; `verify_token` rejects expired tokens.
- `README.md` (Chinese intro section at the top, language/mobile
  notes), `docs/ops.md` (token TTL, pinning behavior).

Unchanged (verified by hash): live `megadeal.db`,
`config.example.yaml`, `requirements.txt`,
`megadeal/data/verticals/coupons.json`,
`megadeal/data/verticals/verified-proxy.json`. No new deal sources, no
new catalog entries, no new features beyond the round scope.

## Tests

Full command, run independently by the coordinator with ports free:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r8-final
```

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 7) | 1040 passed | 88.15 s |
| After round 8 | **1113 passed (+73)** | 100.46 s |

One coordinator run while the orphaned mobile-E2E server still held
port 8765 showed 1110 passed + 3 skipped (the extension/load/mobile
wrappers skipping on "port busy"); with the ports free all three
wrappers run and pass, giving the 1113 total. Each run reported the
existing single Starlette/httpx deprecation warning. The live
`megadeal.db` remained unchanged, SHA-256 before and after:
`57fe29a01885a21012bddfd802c8dbf4453a63f8f7f2681f900df5e5302e76ab`
(263 deals). `config.example.yaml` remained unchanged, SHA-256
`0b28c2c61038a7b4286a841f834dc14080f4e9fcf3c9001f847ed71b122e6149`.
`requirements.txt` remained unchanged, SHA-256
`8e6255f4c9fa67d4623e1ddc3535c6bba3987cc81ea696d160edb6808c3d9602`.

## Live finding: Chinese UI renders correctly, toggle preserves filters

The coordinator spot-checked with TestClient against a temp in-memory
DB (one early check used a stale `megadeal_lang=en` cookie from a
prior request in the same client — the app was correct; the check was
re-run with fresh clients):

- Default `/` renders zh: `lang="zh-CN"`, 总览, 福利.
- `/?lang=en` renders English and sets `megadeal_lang=en` (HttpOnly,
  SameSite=lax, Max-Age 31536000).
- `/deals` in zh shows 仅免费 / 筛选; `/deals/1` in zh shows 判定 /
  真正免费 / 领取 / 评分.
- `Accept-Language: en-US,en` renders English; `/trials` defaults to zh.
- `/extension/README.zh-CN.md` serves (200, 2217 chars).
- `/api/deals` still returns the stable English `verdict` identifier
  `genuinely_free` — API values are unchanged; only rendered UI text
  translates.

## Live finding: mobile E2E passes in a real Chromium viewport

```sh
.venv/bin/python scripts/mobile_e2e.py
```

Result: **10 mobile checks passed; 0 failed.** 12 page/language
cases (`/`, `/deals`, `/deals/{id}`, `/trials`, `/catalog`,
`/verticals`, each in zh and en, plus filtered-toggle and extra
deck/settings/status/price-protection/font/search pages), **44
touch-target checks** (all ≥44px and in viewport), every page
390×844 at DPR 3 with `scrollWidth` 390 (no page-level horizontal
overflow), **zero console errors, zero external requests**.

## Live finding: extension E2E and load test still pass

```sh
.venv/bin/python scripts/extension_e2e.py
.venv/bin/python scripts/load_test.py
```

- Extension E2E: **10/10 checks passed**, zero browser warnings,
  zero console errors, zero external requests.
- Load test: **PASS — 808 requests, 0 non-2xx, 0 5xx, 0 SQLite lock
  errors, 8/8 honest source failures.**

| Endpoint | Requests | p50 ms | p95 ms | max ms |
| --- | --- | --- | --- | --- |
| GET /api/deals | 200 | 1727.57 | 3272.20 | 5181.81 |
| GET /api/deals/1 | 200 | 1566.77 | 2371.85 | 3272.60 |
| GET /api/stats | 200 | 1512.19 | 2299.63 | 3004.62 |
| GET /deals | 200 | 1708.83 | 2602.26 | 3888.19 |
| POST /api/poll | 8 | 4905.43 | 5266.75 | 5266.75 |

In line with round 7; latencies are queueing-bound on this
1.5-shared-CPU VM, not server cost.

## Coordinator spot-checks

- **DNS pinning (code review):** `megadeal/pinned_http.py` resolves
  once per hop, validates every returned address, and opens the socket
  directly to the validated numeric IP via the `_new_conn` override —
  no second DNS lookup at connect time. The original hostname is kept
  for the `Host` header, TLS SNI and certificate verification, and
  proxy CONNECT targets are pinned the same way; `verify=False` is
  refused. The pinning tests (79 focused pinning/token/security tests
  per the notes) stub the socket layer and record the actual connect
  host, Host header, TLS `server_hostname`, `CERT_REQUIRED`, and
  mixed-answer refusal.
- **Token expiry:** `issue_token(store, label, ttl_days=None)` honours
  config `token_ttl_days` (default 90, validated ≤ 36500);
  `verify_token` filters out expired rows; the additive migration adds
  nullable `expires_at` (`batch_c_schema.py:115`); legacy NULL rows
  still verify. The extension E2E (issue-then-use immediately) still
  passes.
- **i18n completeness:** every `STRINGS` key carries non-empty `en`
  and `zh` values that differ (test-enforced); all four verdict-reason
  templates render in zh with numbers intact; the browser extension
  popup stays English this round and its E2E is unchanged.
- **Guard rails held:** no `eval`/`exec`/`os.system`/`shell=True` or
  `innerHTML` sinks introduced (existing compliance tests pass); no
  new dependencies; `requirements.txt` unchanged.

## Remaining thin spots / residual risks for later rounds

- DNS pinning pins the IP validated at resolve time; a hostile DNS
  returning different *public* IPs is still public, not a
  private-target attack. DNS/socket I/O can still outlive a worker
  deadline.
- Legacy NULL-expiry tokens are grandfathered — rotate/revoke them
  manually.
- Restore must be offline; backups are not encrypted (encryption is a
  later-round feature); resolve/containment checks assume trusted
  local roots; the dashboard remains a local admin surface (public
  deployment needs read-only mode plus host protections).
- Mobile proof is Chromium emulation at 390×844, not a physical
  iPhone/Safari test.
- The load proof covers one local process and 200 synthetic deals —
  not sustained production behavior, live-source availability, or
  seed-offer validity.
