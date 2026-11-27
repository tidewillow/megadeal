# Static deployment and the cheapest watchers

## Batch C zero-hardware and reader exports

`python -m megadeal --export-feed-site public` exports stored subscriptions/items:
feeds.json, per-feed recent JSON (`min(total,max(last-seven-days,50))`), full
`_archive.json`, index.html, OPML and RSS. No server is required to browse it.
Run from a repository checkout, then host the generated directory on Pages.
This is also the repo-hosted/osmos-shaped reader: Actions updates + Pages,
no backend. No remote publication is performed by megadeal itself.

Illustrative Actions job shape (operator supplies a private config and a valid
deployment workflow; this is not an executed or published workflow):

```yaml
on:
  schedule: [{cron: '*/30 * * * *'}]
jobs:
  build-feed:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: '3.12'}
      - run: python -m pip install -r requirements.txt
      - run: python -m megadeal --once
      - run: python -m megadeal --export-feed-site public
      # A separately reviewed Pages artifact/deployment step goes here.
```

**Zero-hardware tier: Actions + SMTP.** Four steps: clone → install declared
dependencies → configure platform Secrets → run explicitly. No email password
in a committed .env, no browser, no mailbox login, no account automation.
MEGADEAL_SMTP_HOST/PORT/FROM/USER/PASSWORD are private runtime values. Outbox and
notified_events provide dedup/history; preserve the private SQLite artifact
securely between runs, never publish it with the site. Scheduled public Actions
may pause after 60 days of inactivity and private minutes can cost money; a
free-hosting shape is not an unlimited-price guarantee.

Git as a JSON time-series store: `prices_history.snapshot_to_git_json` writes
daily local snapshots and a today-vs-prior diff, ready for human-reviewed git
commits. It never calls GitHub or commits/publishes. Only actual observations
are exported. Watches begin collecting on day one; no fabricated history.
Structured JSON-LD and same-domain sitemap discovery use surfaces the vendor
already publishes. Permission and robots policies still apply.

Deployment alternatives: Docker Compose is supplied but not built/tested here;
Railway/Vercel/static hosts require separating the persistent private worker
from the static read surface. Cloudflare Workers scheduled trigger → KV →
notify is a **design outline**, not runnable Python support; see
serverless-reminder.md. No VPS is required for the static/Actions shape.

Newsboat URLs/cache-DB import, filter/query compatibility, per-template embed
settings and automatic reload rebuilds are deferred. Do not advertise a
compatibility list or four unsupported attributes without an implementation.
No third-party pastebin sync. The single-file reader uses localStorage and
local JSON import/export only. Browser extensions/userscripts remain Round 4.

The reference deployment is fetch → validate → publish JSON → static browse.
Fetchers run on a schedule and write one JSON file per vertical; category
exports are chunked. `python -m megadeal --export-static public` writes both
catalog and vertical files/pages. `export_catalog_json(store, path)` and
`export_vertical_json(store, path)` build these files. Source files can instead
live in `data/catalog-src/`: `python -m megadeal --catalog-sync data/catalog-src`
validates them and writes `data/catalog/` with index.html and a chunk manifest.
No database or account is required for this folder mode. Serve its output with
any static host; no server is needed to browse the exported JSON. About 100k
items is an architectural target, not a measured benchmark: category loading
and a 250-row render cap bound the browser UI, not total storage.

Local directory and object storage use the same source/export shape. Only local
directory sync is implemented; upload to object storage is an operator step.
Local-filesystem-only: NAS/NFS/SMB locking and atomicity are unsupported.

The site loads exported JSON with zero backend and no API keys at page load.
Mark as collected / hide collected use localStorage: no account, no server,
no sync. Upcoming giveaways may be browsed before their start date. Sort by
ending-soon/newest/title. Reading positions can use a localStorage profile key;
megadeal is not a reader app and does not sync positions between devices.
Offline mode requires an operator-added service worker/cache policy; a PWA
manifest is a documented extension, not shipped offline capability. Newsletter
signup and free-tier-change email subscriptions are out of scope; no email is
collected without consent or a double opt-in service.

Use a scheduled Actions workflow to invoke your explicit fetch jobs, run
`python -m megadeal --verify-catalog`, test, and publish exports. A failed fetch
must retain the previous good output; never publish an empty replacement.
Keep keys only in workflow secrets during fetch, never in exported JSON.

For the cheapest value watcher, schedule every 30 minutes, keep the last
normalized value in a file, compare on the next run, and route a change through
the existing notify router to an opt-in Discord/Slack/ntfy webhook. No new
notification transport or receiver is implemented by Batch B. Once daily is
sufficient for tierwatch page facts; `watchlist.json` has name/url/care fields.
`python -m megadeal --tierwatch NAME` snapshots regex-extracted facts only if
each evidence quote appears verbatim. `--tierwatch-compare NAME` compares the
last two snapshots without fetching; `--tierwatch NAME --wayback YYYYMMDD`
replays a public Wayback available capture then the live page. A care note
affects only the extractive summary, never extraction. A local open-weight
model extractor is an extension and must still pass the same quote check.

Scheduled public-repo workflows may pause after 60 inactive days; private
repositories consume their plan's Actions minutes. No free compute guarantee.
GitHub hosting/publishing is an operator choice; this batch publishes nothing.

Public-facing megadeal instances must set `MEGADEAL_READ_ONLY=1`; the HTTP write
boundary returns 403 `read-only mode`, import helpers refuse writes, the poller
refuses mutation, and the initialized app Store receives an SQLite write guard.
Keep a full writable instance private/loopback. This is not authentication.
