# Token economics and honest cost records

megadeal does not sell tokens, run a token exchange, or require a paid AI
provider. Normal collection and browsing use deterministic local code. This
table distinguishes AI tokens from network, hosting, or provider charges.

| Operation | AI tokens used by megadeal | Other cost / limit |
| --- | --- | --- |
| MCP initialize, discovery, tools/list, resources/list | None; local | Calling agent may separately bill for context |
| Stored search, get_deal, source_health, catalog, trials, price_history | None; local SQLite/files | Agent context/response tokens are external |
| Watch validation/create/delete, Atom, SSE | None; local | User consent required for creation; client reconnect cost |
| Recorded manual outcome | None; local | Explicit confirmation required; never a redemption |
| RSS/JSON/public HTML polling, CLI probe | None | Source rate limits, bandwidth; blocked sources stay blocked |
| Selector extraction/generation heuristic, fingerprints | None; stdlib only | Heuristics can miss products or changed markup |
| Snapshot publication and digest selection | None; local | Disk storage; notify delivery may have provider charges |
| Optional LLM review / report overview | Provider-reported input/output tokens if available | Prices unknown unless explicitly supplied and evidenced |
| Agent reasoning or LLM-based selector repair | Calling agent's tokens | Repair is an extension point, not implemented in megadeal |

No price lookup, billing synchronization, or automatic AI cost accounting is
implemented. Existing optional LLM requests do not persist token usage or
provider prices. Lack of usage metadata is **unknown**, not a measured zero.
For local code the claim is “no AI call,” not a promise of free infrastructure.

## Cost-ledger interchange fields

These are documented fields for a deployment's external cost ledger, not a
claim that megadeal currently captures or stores them. The outcome ledger
(`outcomes`: id, deal_id, outcome, created_at) is a separate, implemented table.

| Field | Meaning / honest unknown value |
| --- | --- |
| operation_id, operation, recorded_at | Stable request id, operation name, UTC timestamp |
| provider, model | Actual configured provider/model, otherwise null |
| input_tokens, output_tokens | Measured usage only; null when not returned |
| input_unit_price, output_unit_price, price_unit | Verified tariff and unit (e.g. per million tokens), otherwise null |
| currency, pricing_source, pricing_observed_at | Currency and evidence for the tariff, otherwise null |
| total_cost | Computed only from measured usage and verified prices; otherwise null |
| cost_status, reason | measured / unknown / no_ai_call, with an explanation |

Publish unknown monetary totals as `unknown`. Never fill an unavailable price
with `$0.00`, estimate usage as measured usage, or infer savings from a title.
Deal `discount_reference` likewise needs an actual same-currency observation.
