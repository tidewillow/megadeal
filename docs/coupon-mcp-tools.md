# Coupon and Batch C agent tools

`python -m megadeal --mcp` uses an additive wrapper around Batch A's unchanged
server. The same wrapper serves `POST /mcp`. `search_coupons`,
`get_store_offers`, `find_coupons`, `find_store_deals` accept optional merchant
and read only vendor-published non-dead records. Sample unverified codes never
appear as verified results. No key, account, checkout or code auto-testing.

Search tools accept `compact: true` (default for deal search) and
`format: "toon"`. TOON-like encoding is a local tagged, columnar format idea,
not external TOON compatibility; savings depend on the payload. All plain JSON
values round-trip. Errors carry ok:false with auth_required, shop_not_trackable,
request_failed, rate_limited, not_found or internal.

Every serialized deal carries cleaned url/product_url, raw_url for inspection,
affiliate_url:null and `no affiliate relationship — links are cleaned of
trackers`. No affiliate URLs are invented. Only explicit `scan_website` can
request a bounded health scan; catalog/search reads never fetch. Existing MCP
validation/consent remains required for persisted watches. A newly constructed
server sees existing watches because state is in SQLite, not chat memory.
