# Round 8 — Chinese dashboard, mobile usability and residual risks

Work uses repository files and the existing environment only. No external
documentation, dependencies, catalog entries or deal sources are added. All
fixtures use temporary databases; the live database and protected seeds stay
untouched. Work and verification are recorded as each task is completed.

## Task 3 — completed, focused verification

Public HTTP now resolves all answers once per redirect hop and rejects mixed
public/private sets. Its Requests adapter opens a numeric socket directly,
preserving the hostname for Host, SNI and certificate verification. Explicit
HTTP(S) proxy connections are pinned too; CONNECT uses the validated target IP.
There is no process-wide DNS monkeypatch and no hostname lookup at connect time.

The additive migration adds nullable `api_tokens.expires_at`. New tokens default
to 90 days (`token_ttl_days`); explicit short TTLs are supported. Legacy NULL
expiry rows remain valid until revoked. Invalid or expired timestamps fail
closed. Token stripping from backups is unchanged.

The focused pinning, token and existing security suite passed **79 tests**.
Socket stubs exercise the real Requests adapter and urllib3 connection: a second
DNS answer would be private, but resolution happens once and `socket.connect`
receives only the validated numeric IP. Tests record original Host, TLS
server_hostname, CERT_REQUIRED, mixed-answer refusal and redirect-hop pins.
Token tests advance a clock without sleeping; cover short/default/configured TTL,
legacy migration, NULL grandfathering, revocation/401 and invalid TTL.

The first full-suite run hit **10 sandbox socket failures, 1030 passes**. The
permitted loopback rerun passed all **1040 existing tests** (88.54 s; one existing
Starlette/httpx warning). This rerun includes Task 3 and precedes UI changes; it
is not a claim of a pristine pre-edit rerun. Tests use temporary databases.

## Task 1 — implementation and focused checks

The request language lives in resettable context variables; precedence is query,
cookie, weighted Accept-Language, then Chinese. The language toggle retains the
path, repeated query values and filters. Valid explicit choices set a persistent
HttpOnly SameSite cookie. API identifiers and fetched/source text are untouched.

The translation table contains bilingual shell/page/form/action copy and all four
verdict templates. Trusted HTML literals are localized before interpolation;
there is no assembled-page translation or browser DOM replacement. JavaScript
messages are localized as quoted string literals. Verdict/score/friction render
helpers preserve numeric input and raw API data. The Chinese extension guide is
served beside the original; the popup and extension E2E source remain unchanged.

`language` is a validated config/browser setting and stored preference, default
Chinese. New digests, both trial-reminder paths and test notifications use it.
Changing a web cookie/query never changes this preference or existing outbox rows.
Custom digest titles and fetched/curated resource descriptions remain data.

Focused existing page/font/price/extension/digest/trial tests: **100 passed**.
The first new i18n pass had 48 passes and one incorrect test expectation about
the existing decoded `verdict_json` API shape; that assertion is corrected while
preserving the stable API contract. All **49 i18n tests passed** in the next
combined run (68 passes; one proxy-TLS stub signature needed adjustment).

## Task 2 — completed, measured browser proof

Small-screen CSS adds stacked controls, 44px touch heights, one-column cards and
definition lists, contained generic tables and labelled deal cards. Deck columns
stack only under 640px. The new mobile harness imports the existing stdlib CDP
helpers, uses temporary fixtures and emulates 390×844, DPR 3, mobile. It checks
both languages, page width, action/filter target bounds, toggle/action behavior,
console errors and outside requests. Chromium initially supplied its own English
Accept-Language header; the harness now explicitly clears that header to test
the application's no-preference Chinese default. A long unbroken fixture summary
then exposed detail-page overflow; mobile-only inherited word wrapping closes it.

The real Chromium run passed **9 check groups**: **12 core page/language cases**
for `/`, `/deals`, `/deals/{id}`, `/trials`, `/catalog`, `/verticals`; **44 core
touch-target checks**, all at least 44px and fully within the viewport after
scrolling into view. Every core case measured **390×844, DPR 3, scrollWidth 390**.
Additional passes check filtered toggles, translated claim/favorite updates, the
detail form, and Chinese deck/settings/status/price-protection/catalog-search/
font pages. **Zero console errors; zero external requests.** The profile, app,
config and database are temporary and removed on exit. This is Chromium mobile
emulation, not a physical iPhone/Safari verification.

## Residual risks and limits

| Risk | Status | Boundary / operational guidance |
| --- | --- | --- |
| DNS rebinding to private targets | Closed with regression proof | Connect uses the validated numeric address. TLS still verifies the hostname. Different public answers remain public, not a private-target attack. DNS resolution/socket I/O can still outlive a worker deadline. |
| Non-expiring bearer tokens | Closed for newly issued tokens | Newly issued tokens expire after configured TTL (90 days by default); legacy NULL rows are grandfathered. Rotate/revoke legacy tokens manually. |
| Restore over an open database | Documented, cannot safely close in-process | Restore must be offline: force cannot replace files another SQLite process still uses safely. Stop all users of the destination first. |
| Backup confidentiality | Documented; encryption deferred | Backups are not encrypted and retain personal records and pending outbox work. Keep private, separate from keys; review pending sends before restarting delivery. |
| Local path replacement races | Documented; trusted local roots required | A hostile local writer can race resolve/check/open. Isolate writable volumes from hostile writers. |
| Dashboard authentication | Documented; local admin scope | This is a local admin surface, not a multi-user auth service. Public deployment requires read-only mode plus host protections. |
| Capacity evidence | Documented; bounded proof | One local process and 200 synthetic deals do not prove sustained production behavior, live-source availability or seed-offer validity. |

## Final verification (coordinator, independent runs 2026-11-27)

The Codex run was interrupted (connection drop) after ~39 min, before it
retrieved the final standalone results and completed this section, so the
coordinator verified the round independently from the files on disk. One
orphaned mobile-E2E app server + Chromium from Codex's interrupted run
were still holding ports 8765/9222; the coordinator stopped them (temp
fixtures only) before re-running.

- Full suite: `.venv/bin/python -m pytest tests -q -p no:cacheprovider
  --basetemp=/tmp/megadeal-r8-final` → **1113 passed** (1040 baseline +
  73 new), 1 pre-existing Starlette/httpx deprecation warning, 100.46 s.
  An earlier coordinator run with the orphaned server still holding port
  8765 showed 1110 passed + 3 skipped (the extension/load/mobile
  wrappers skipping on "port busy"); with the ports free all three
  wrappers run and pass, giving the 1113 total.
- Extension E2E standalone: `.venv/bin/python scripts/extension_e2e.py`
  → **10/10 checks passed**, zero browser warnings, zero console errors,
  zero external requests.
- Load test standalone: `.venv/bin/python scripts/load_test.py` →
  **PASS, 808 requests, 0 non-2xx, 0 5xx, 0 SQLite lock errors, 8/8
  honest source failures**:

  | Endpoint | Requests | p50 ms | p95 ms | max ms |
  | --- | ---: | ---: | ---: | ---: |
  | GET /api/deals | 200 | 1727.57 | 3272.20 | 5181.81 |
  | GET /api/deals/1 | 200 | 1566.77 | 2371.85 | 3272.60 |
  | GET /api/stats | 200 | 1512.19 | 2299.63 | 3004.62 |
  | GET /deals | 200 | 1708.83 | 2602.26 | 3888.19 |
  | POST /api/poll | 8 | 4905.43 | 5266.75 | 5266.75 |

  In line with round 7 (latencies are queueing-bound on this
  1.5-shared-CPU VM, not server cost).
- Mobile E2E standalone: `.venv/bin/python scripts/mobile_e2e.py` →
  **10 mobile checks passed**, 12 page/language cases, 44 touch-target
  checks, every page 390×844 DPR 3 with scrollWidth 390, zero console
  errors, zero external requests.
- Live spot-checks (coordinator, TestClient, temp in-memory DB):
  default `/` renders zh (`lang="zh-CN"`, 总览, 福利); `?lang=en`
  renders English and sets `megadeal_lang=en` (HttpOnly, SameSite=lax,
  1 year); `/deals` zh shows 仅免费/筛选; `/deals/1` zh shows 判定/
  真正免费/领取; `Accept-Language: en` renders English; `/trials`
  defaults to zh; `/extension/README.zh-CN.md` serves (200, 2217
  chars); `/api/deals` still returns the stable English `verdict`
  identifier `genuinely_free`.
- DNS pinning code-reviewed (coordinator): `megadeal/pinned_http.py`
  resolves once per hop, validates every address, opens the socket
  directly to the validated numeric IP (`_new_conn` override — no
  second DNS lookup), keeps the original hostname for the Host header,
  TLS SNI and certificate verification, and pins proxy CONNECT targets
  the same way; `verify=False` is refused.
- Protected-file hashes (unchanged from round 7): live `megadeal.db`
  `57fe29a01885a21012bddfd802c8dbf4453a63f8f7f2681f900df5e5302e76ab`
  (263 deals, 90 tables), `config.example.yaml`
  `0b28c2c61038a7b4286a841f834dc14080f4e9fcf3c9001f847ed71b122e6149`,
  `requirements.txt`
  `8e6255f4c9fa67d4623e1ddc3535c6bba3987cc81ea696d160edb6808c3d9602`,
  `megadeal/data/verticals/coupons.json`
  `9d2b1cac0d6a635de8cf4b9a41c0c870f1f4144f5201d5cc1ea0ecf6f05f90b9`,
  `megadeal/data/verticals/verified-proxy.json`
  `cb020266af7839662d00722c68eb53498849ad3dcff9d55d9b494890ebcdefd6`.
  No new deal sources, no new catalog entries. README carries a
  Chinese intro section; `docs/ops.md` records the token TTL and the
  pinning behavior.
