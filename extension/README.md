# megadeal manual browser helper

Manifest V3, vanilla JavaScript, no build step. Permissions are exactly
`activeTab` and `storage`, plus one API origin. There are no content scripts,
cookies permission, background page, remote scripts, checkout selectors, or
injected DOM in the extension. The service worker does no network work on
install. Each popup query is initiated by opening the popup on the current tab.

## Install and revoke

1. Start megadeal locally with `--ui-only --port 8765` (default bind 127.0.0.1).
2. On the dashboard overview, find **Browser extension**, click **Issue browser
   extension token**, and copy the token while it is shown. The dashboard does
   not persist its plaintext; the server stores salted hashes only.
3. In Chrome's extensions manager enable Developer mode, choose **Load unpacked**,
   and select this `extension/` directory.
4. Open the extension's options, set `http://127.0.0.1:8765`, paste the token,
   and choose **Save and check status**. Status shows valid, revoked, or an
   invalid/unavailable explanation. Tokens stay only in `chrome.storage.local`,
   never sync storage, website storage, source files, URLs, or console output.
5. Open a shop tab and click the browser-action button. Read the stored verdict,
   honest labels, evidence, verification date, codes, reminders and detections.
   A verified date over 30 days old stays visible and is marked STALE.
6. To revoke, paste that token in the overview's **Token to revoke** form. The
   active salted hash is deleted. A salted-hash tombstone allows a later request
   to say `token revoked`; the token itself is never retained. The popup stops
   on 401 and says “Token revoked — get a new token from the megadeal dashboard”.
   Issue a replacement and save it in options. For a lost token, remove the
   extension profile's access using your local database administration process.

For another API origin, edit the **one** `host_permissions` entry in manifest.json,
reload the unpacked extension, then save that same origin in options. Do not add
wildcards or additional origins. The worker rejects a configuration outside that
single manifest origin and refuses redirects. No CORS wildcard is needed.

## Manual operation and trust

AugmentedSteam-style in-page overlays need content scripts, which this
minimal-permission design forbids. The verdict surface is the browser-action
popup for the current tab, NOT an overlay and NOT injected DOM.

**Try best code** calculates net savings from the entered cart total using the
existing ledger, minimum order, category restrictions, max discount, extra cost,
and expiry. It excludes dead codes (below 20% success with at least five attempts).
Headline percent and net saving are separate fields. The user must “paste this
code yourself at checkout — nothing is auto-filled”. No checkout, purchase,
automatic claim, enrolment, booking, or merchant request takes place. Unknown
merchant hosts return no codes. Synthetic seed data is not a live-verified offer
and unpublished samples are excluded. The bundled seed currently has no live
published coupon; import only appropriately licensed, vendor-published records.

Voucher reminders read expiry from the local campaign ledger. The heads-up is
site-specific; the reminder list shows all due vouchers. Windows clamp to 1–30
days with an explicit result flag. **Snooze 1 day** hides a voucher for 24 hours.
Missing/invalid expiry never invents a reminder; past expiry is excluded.

**Watchers detect, humans grab.** The popup may show free-game detections from
the local API, but there is NO automated account operation and NO one-shot
voucher-chain attempt. First-seen timestamps are observations, not proof of
continued availability or successful redemption. Page fetching alone does not
prove an official page or checkout test: honest labels require explicit stored
boolean evidence. Stale verification dates remain visible.

PromoBase trust posture: the helper has no server of its own, no analytics,
no telemetry or recipient tracking, and no network requests except to the single
configured megadeal origin. megadeal itself is your existing local API; no hosted
backend is introduced. Codes stay in the Chrome profile (`chrome.storage.local`)
as a local cache per host; expired codes stay listed marked **Expired**, never
silently dropped. Cached codes absent from the latest API result say cached —
recheck terms. No affiliate params are added; disclosures say “no affiliate
relationship”. Untrusted data is rendered with textContent, never HTML. The
profile cache is not encrypted; protect your OS account. Revocation stops API
access but does not remotely erase a previously cached code.

## Optional GreasyFork userscript

`megadeal.user.js` is a separate, opt-in surface, not part of the minimal
extension's permissions. It carries an MIT license header and only a reserved
placeholder `@match *://shop.example.test/*`. Replace that entry with each shop
host you explicitly choose, or add similarly narrow entries. Never use
`@match *://*/*`. No shop runs it by default. Set `MEGADEAL_ORIGIN` to the local
loopback origin (default port 8765); `@connect` allows only 127.0.0.1.

The floating panel is hidden by default; **Show megadeal coupons** toggles it
and starts the local query. Paste an install token into the prompt: it lives
only in userscript memory for that page, never the merchant's localStorage.
The script sends only that page's URL to the local coupon API, no third-party
requests, affiliate parameters, redirects, or purchases. Expired codes are
visibly Expired. Cashback touches real money and only explicit approval flows
are allowed; this script NEVER triggers cashback or cashback activation.

Original code was written from the supplied specification and local project;
no reference implementation or external documentation was fetched. Browser and
userscript-manager end-to-end testing still requires a real browser install.
