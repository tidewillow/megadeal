# Keyless RSS recipes

These are configuration recipes for the existing `rss` adapter. They are
examples, not a promise of present availability; this batch performed no live
external requests. Keep them disabled until you choose and test a feed. Fetch
once per normal polling interval (default ten minutes), respect site terms
and rate limits, and disable a feed that persistently blocks access.

| Source | Public feed recipe | Limits / failure behavior |
| --- | --- | --- |
| Slickdeals front page | `https://slickdeals.net/newsearch.php?mode=frontpage&searcharea=deals&searchin=first&rss=1` | RSS availability may change; no login, coupon redemption, or affiliate rewriting |
| OzBargain deals | `https://www.ozbargain.com.au/deals/feed` | Regional offers, expiry may lag; no guarantee of price availability |
| Reddit Freebies | `https://old.reddit.com/r/freebies/.rss` | Public RSS, may return 403/429; no retries to evade limits |
| Reddit Deals | `https://old.reddit.com/r/deals/.rss` | Same guest/rate-limit restrictions |
| Reddit PaidForFree | `https://old.reddit.com/r/PaidForFree/.rss` | Same restrictions; subreddit availability can change |

```yaml
rss_feeds:
  - name: OzBargain recipe
    url: https://www.ozbargain.com.au/deals/feed
    enabled: false
  - name: Reddit Freebies RSS recipe
    url: https://old.reddit.com/r/freebies/.rss
    enabled: false
```

## Your own RSSHub instance

Use a full URL with your own configured base. There is no default RSSHub host
in the collector. These illustrative hosts must be replaced; YAML does not
interpolate a base variable.

```yaml
sources:
  - name: Telegram public channel via my RSSHub
    kind: rss
    url: https://your-rsshub.example.test/telegram/channel/channel_name
    enabled: false
  - name: SMZDM keyword via my RSSHub
    kind: rsshub
    url: https://your-rsshub.example.test/smzdm/keyword/headphones
    enabled: false
```

The Telegram route is an RSS recipe, not a `telegram_rss` collector. It reads
public channel feeds only, never a Telegram login or private channel. The
`/smzdm/keyword/<kw>` path is a config example only; megadeal consumes its
RSS/Atom output and never fetches smzdm.com directly. You are responsible for
your instance's supported routes, permissions and terms. There is no direct
Jiji/Xianyu/SMZDM scraper or fallback scraping pipeline.

A successful HTTP response with no parsed entries is reported as
`site may have changed (0 items parsed)`, not silently treated as healthy.
Malformed or unavailable feeds retain existing stored deals and snapshots.
