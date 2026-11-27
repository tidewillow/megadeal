# Vertical surfaces checklist

Every Batch B registry slug has `python -m megadeal --vertical SLUG` listing
seed/imported data. Seeds remain specification-reviewed, not live-verified.
The existing Batch A MCP list_catalog/search_deals cover stored catalog/deals.
The additive MCP wrapper adds coupon reads and persisted watch reads.

For each new vertical check: CLI list, read-only MCP query, llms.txt pointer,
source provenance/date, per-file license/attribution, expiry and sample label.
Batch A owns llms.txt/SKILL.md and Batch B owns the vertical registry; neither
was edited here. Standalone `finance.py` and `travel.py` provide pure functions
without changing Batch B files. Integrating those slugs into Batch B's registry
and its MCP/llms catalog is deferred to the owning run. No live finance/travel
data adapters or booking/payment functions are implemented.
