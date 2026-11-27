# Domain renewal and expiry cron

The free-domain lifecycle is register → 365-day term where offered → renewal
window → expiry. The DigitalPlat seed records a 120-day renewal window as a
specification claim, not current verification. Freenom is stale/unverified and
largely discontinued. Free domains may be reclaimed; do not entrust critical
identities to them. Renew manually under the provider's current rules.

Cheapest deployment: daily Actions cron, load the local inventory, apply
expiry_check_due, run the explicit public-data check, then route an alert to
an opt-in Telegram destination through NotifyRouter. No server or registrar
credentials are required. Public workflows can pause after 60 inactive days.
Never copy bypass or automated-renewal code from renewal-script references.

Use public structured RDAP first. Minimal-query refresh ladder: 9 months,
3 months, 2 months, 1 month, 2 weeks and 1 week to expiry; refresh on a known
nameserver change. Between thresholds, cache for 90/30/14/7/3/1 days as the
expiry approaches. Warning runway includes 90 days and the 7/3/1-day reminders.
This is a good-citizen polling budget, not a WHOIS website scrape.

Estate sweeps inventory client/domain/host, check RDAP/CT/DNS/TLS, store results
and emit typed changes with a cursor. Each change is one ticket-shaped event;
consumers persist the returned cursor. Failed and cached-not-due checks remain
explicit in the unverified report section. Certificate Transparency discovery,
stale-renewal checks and CAA issuer audits require explicit input evidence;
first-ever means first in the supplied history, not proof of global novelty.
The CAA audit helper consumes already-resolved CAA identities; issuer display
names alone are not a reliable CAA identity mapping.

`python -m megadeal --estate-sweep` runs the inventoried estate.
`python -m megadeal --domain-lookup example.org` prints an explicit lookup.
The local personal ledger uses git-ignored data/domains.json: notes, tags,
manual expiry, adjustable 7–90-day badges, filters, CSV, JSON backup/restore,
ICS with 30/7-day alarms, and configurable refresh hours. Manual dates for
registries hiding expiry (such as .de/.eu) remain until a newer queried date
is observed. A corrupt file is renamed domains.json.bozuk-TIMESTAMP before
opening an empty ledger. SQLite holds the per-client estate and change feed;
the personal JSON file is separate, not a second source silently overriding it.

Deletion forecast is registry-reported only when available; expiry does not
prove deletion. Watch → forecast → alert → acquire manually via the registrar.
There is no purchase/renew/transfer API, DNS editing or uptime monitor. Targets
must be public. Local estate mutation endpoints require same-origin requests;
the host check guards DNS rebinding, CSP is strict, displayed text is escaped,
and CSV formulas are forced to text. No authentication: keep it loopback.
