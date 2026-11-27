# Source capabilities and budgets

`source_model.capabilities(kind)` declares fetch/search/watch/notify for the
new normalized stream. `SourceItem` has title, URL, published_at, source, kind,
summary. Library generators, `--vertical`, and MCP expose the same stored data;
there is no duplicate collector per surface. Unknown capabilities are never
counted as supported. Travel's matrix is generated from registered declarations;
no App/emulator connectors are imported or displayed.

| Kind | Fetch | Search | Watch | Notify | Suggested minimum | Request budget |
|---|---|---|---|---|---|---|
| RSS/Atom | yes | stored only | yes | yes | 600 s | 1 request/check |
| Configured public JSON | yes | stored only | yes | yes | 900 s | 1 request/check |
| GitHub release feed | yes | stored only | yes | yes | 3600 s | 1–3 requests/check |
| Manual import | no | yes | no | no | not polled | 0 |
| Authenticated UI | no | no | no | no | out of scope | 0 |

These are conservative example budgets, **not claims about published provider
limits**. Read the source's own policy before enabling it. Fifty watches at
15-minute intervals still share per-source collection; do not fetch once per
watch. Configure `source_limits.<name>.max_lookback_days`, `max_items`, and
`safe_minimum_seconds`; `clamp_request` clamps/warns rather than inventing data.
`source_intervals` and `time_between_checks` describe scheduling overrides.
`stagger_checks` produces A+D, then B+E, then C for three slots with 2s spacing.
The existing Batch A adapter loop is preserved. When source_intervals is
configured, the scheduler filters due sources and invokes that same loop in
staggered groups. Without overrides, existing collection behavior is unchanged.

`ttl_seconds`: prices 300, history 86400, feeds 600. `ttl_for` is the single
lookup helper. Price-history reads are append-only observations, not fetches.
No adapter in this batch hard-codes a feed URL: configured source URLs live in
config.yaml; documented public defaults remain in config.py. Feed discovery
returns candidates; subscription is a separate, disabled-by-default action.

Schema: `source-item.schema.json`. New adapters map into this model, then
sanitize → classify → deduplicate; downstream stages do not need connector code.
