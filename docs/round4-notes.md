# Browser surfaces — Round 4 Batch A

- **Built — extension** in `extension/` and `megadeal/web_extension.py`: Manifest V3, activeTab + storage +
  one API origin only; no content scripts or cookie access; revocable install
  token. Stored verdicts live in the browser-action popup, not an overlay.
- **Built — coupon-local posture** in `extension/service-worker.js`: coupon cache stays in the Chrome profile; expired entries remain visibly
  Expired. No helper server or analytics; requests only to the one configured
  megadeal origin. Unpublished synthetic sample codes remain excluded.
- **Built — voucher reminders/snooze** in `megadeal/vouchers.py`: site reminders, heads-up and durable one-day snooze ship in the
  local API and popup. Windows clamp to 1..30 days with explicit metadata.
- **Built — userscript** in `extension/megadeal.user.js`: coupon query surface ships with a reserved placeholder host;
  users explicitly edit its narrow host matches. Local API only, no affiliate
  hijack. Cashback touches real money and only approval flows are allowed;
  this script never activates it.
- **Built — free-games detect/manual surface** in `extension/popup.js` and `megadeal/games.py`: existing-session extension is a detect/manual surface here;
  no automated account operation or one-shot voucher-chain attempt is allowed.

See `extension/README.md` for install, origin changes, revocation, trust posture
and browser verification limitations. API additions are in `docs/openapi.yaml`.
No live merchant/code verification or browser-manager end-to-end run is claimed.

## Round 4 Batch B

- **Built — disposable mail gateway** in `megadeal/tempmail.py` and
  `megadeal/web_round4b.py`: injected-session GuerrillaMail, explicit offline
  StubProvider, bounded code polling, sanitization and cached failure health.
  Your own opt-in disposable inboxes only; free mail is public/shared, never
  sensitive mail. State/capabilities are memory-only and restart loses inboxes.
  mail.tm is an explicit unsupported-auth stub: the supplied allowed endpoints
  omit bearer-token bootstrap. No account/password or invented endpoint is used.
- **Built — monitor-only price protection** in `megadeal/price_claims.py`:
  purchases, same-currency post-purchase observations, idempotent drop checks,
  purchase-date deadlines, evidence drafts and user-recorded outcomes.
  `/price-protection` is the dashboard; `POST /api/deals/{deal_id}/history`
  imports explicitly manual price evidence. No currency conversion or automatic
  expiry decision; past dates remain visible for merchant-policy review.
- **Built — agent/API documentation** in `docs/openapi.yaml`, `SKILL.md` and
  `llms.txt`; original Batch B/C supplements remain separate and unchanged.
- **Built — pytest tmp fix retained** in `tests/conftest.py`: shared `store`
  uses `:memory:`; only `file_store` tests use persistent files. Measured runs
  and loopback smoke results are recorded in `docs/round4b-verification.md`.

**No automated account operation:** megadeal watches and drafts; you file the
claim yourself — nothing is ever auto-filed, auto-enrolled, purchased or booked.

Surveyed or unverified references grant neither a license nor permission to
scrape. No external code has been copied.
