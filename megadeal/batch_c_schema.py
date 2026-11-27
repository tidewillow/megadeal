"""Additive Batch C migrations; no Batch A/B tables are reconstructed."""

from .utils import validate_identifier


def migrate(connection):
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS mod_queue(id INTEGER PRIMARY KEY, payload TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending', reason TEXT, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reputation(user_key TEXT PRIMARY KEY, score INTEGER DEFAULT 0,
            trust_level INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS community_items(id TEXT PRIMARY KEY, title TEXT NOT NULL,
            created_at TEXT NOT NULL, merged_into TEXT);
        CREATE TABLE IF NOT EXISTS vote_history(id INTEGER PRIMARY KEY, item_id TEXT NOT NULL,
            original_item_id TEXT NOT NULL, user_key TEXT NOT NULL, direction INTEGER NOT NULL,
            weight REAL NOT NULL, ip_hash TEXT NOT NULL, created_at TEXT NOT NULL,
            UNIQUE(original_item_id,user_key));
        CREATE TABLE IF NOT EXISTS hot_picks(user_key TEXT, week TEXT, item_id TEXT, updated_at TEXT,
            PRIMARY KEY(user_key,week));
        CREATE TABLE IF NOT EXISTS code_ratings(code TEXT, user_key TEXT, rating INTEGER,
            PRIMARY KEY(code,user_key));
        CREATE TABLE IF NOT EXISTS community_intake(issue_id TEXT PRIMARY KEY, payload TEXT,
            status TEXT, commit_ref TEXT);
        CREATE TABLE IF NOT EXISTS marketplace_listings(id INTEGER PRIMARY KEY, user_key TEXT,
            title TEXT, price REAL, country TEXT, photo_urls TEXT, contact TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS coupon_stats(code TEXT PRIMARY KEY, attempts INTEGER DEFAULT 0,
            successes INTEGER DEFAULT 0, last_tried_at TEXT, status TEXT DEFAULT 'active');
        CREATE TABLE IF NOT EXISTS validity_reports(id INTEGER PRIMARY KEY, code TEXT,
            reporter_hash TEXT, verdict TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS promotion_campaigns(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS promotion_vouchers(id TEXT PRIMARY KEY, campaign_id TEXT NOT NULL,
            code TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS voucher_snoozes(voucher_id TEXT PRIMARY KEY,
            snoozed_until TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS promotion_redemptions(id INTEGER PRIMARY KEY, voucher_id TEXT NOT NULL,
            idempotency_key TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS promotion_audit(id INTEGER PRIMARY KEY, event TEXT,
            payload TEXT, created_at TEXT);
        CREATE TRIGGER IF NOT EXISTS promotion_audit_no_update BEFORE UPDATE ON promotion_audit
            BEGIN SELECT RAISE(ABORT,'append-only audit'); END;
        CREATE TRIGGER IF NOT EXISTS promotion_audit_no_delete BEFORE DELETE ON promotion_audit
            BEGIN SELECT RAISE(ABORT,'append-only audit'); END;
        CREATE TABLE IF NOT EXISTS snipe_verdicts(id INTEGER PRIMARY KEY, listing TEXT,
            requirement TEXT, verdict TEXT, reasons TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS blocked_sellers(seller_id TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS price_arbitrations(id INTEGER PRIMARY KEY, candidates TEXT,
            choice TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS needs(id INTEGER PRIMARY KEY, text TEXT, keywords TEXT,
            created_at TEXT, status TEXT DEFAULT 'active');
        CREATE TABLE IF NOT EXISTS need_baselines(source TEXT PRIMARY KEY, seen TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS ai_tasks(id INTEGER PRIMARY KEY, need_text TEXT, status TEXT,
            analysis_standard TEXT, progress INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS ai_cost_ledger(id INTEGER PRIMARY KEY, tier TEXT, model TEXT,
            tokens_in INTEGER, tokens_out INTEGER, cost_usd_or_null REAL, created_at TEXT);
        CREATE TABLE IF NOT EXISTS key_pool(key_id TEXT PRIMARY KEY, provider TEXT, status TEXT DEFAULT 'active',
            disabled_until TEXT, consecutive_failures INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS not_sent(id INTEGER PRIMARY KEY, search_id TEXT, deal_id TEXT,
            reason TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS need_alerts(id INTEGER PRIMARY KEY, alert_key TEXT UNIQUE,
            search_id TEXT, deal_id TEXT, payload TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS alert_rules(id INTEGER PRIMARY KEY, payload TEXT NOT NULL,
            status TEXT DEFAULT 'active', last_fired_at TEXT, fires_today INTEGER DEFAULT 0, fire_day TEXT);
        CREATE TABLE IF NOT EXISTS claimed_value(deal_id INTEGER PRIMARY KEY, claimed_value REAL,
            currency TEXT, claimed_at TEXT);
        CREATE TABLE IF NOT EXISTS run_stats(id INTEGER PRIMARY KEY, run_id INTEGER, enrolled INTEGER,
            already_claimed INTEGER, expired INTEGER, total INTEGER, saved_eur REAL, created_at TEXT);
        CREATE TABLE IF NOT EXISTS price_protection(deal_id INTEGER PRIMARY KEY, purchase_price REAL,
            purchased_at TEXT, current_price REAL, drop_detected_at TEXT, claim_status TEXT);
        CREATE TABLE IF NOT EXISTS reminder_deliveries(id INTEGER PRIMARY KEY, reminder_key TEXT UNIQUE,
            trial_id INTEGER, channel TEXT, status TEXT, attempts INTEGER DEFAULT 0,
            outbox_id INTEGER, sent_at TEXT, next_retry_at TEXT);
        CREATE TABLE IF NOT EXISTS ledger_drafts(id INTEGER PRIMARY KEY, payload TEXT, status TEXT DEFAULT 'draft');
        CREATE TABLE IF NOT EXISTS ledger_entries(id INTEGER PRIMARY KEY, payload TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS quota_history(id INTEGER PRIMARY KEY, service TEXT, used REAL,
            quota_limit REAL, recorded_at TEXT);
        CREATE TABLE IF NOT EXISTS notification_groups(name TEXT PRIMARY KEY, channels TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS domain_reminder_settings(domain TEXT PRIMARY KEY,
            threshold_days INTEGER NOT NULL, notification_group TEXT);
        CREATE TABLE IF NOT EXISTS subscriptions_ledger(id INTEGER PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS ledger_payments(id INTEGER PRIMARY KEY, subscription_id INTEGER,
            previous_due TEXT, next_due TEXT, amount REAL, paid_at TEXT, undone INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS key_entries(id TEXT PRIMARY KEY, payload TEXT, status TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS key_reports(id INTEGER PRIMARY KEY, entry_id TEXT, reporter_hash TEXT,
            verdict TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS key_handouts(code_hash TEXT PRIMARY KEY, purchase_id TEXT UNIQUE,
            device_id TEXT, status TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS saved_items(id INTEGER PRIMARY KEY, deal_id INTEGER UNIQUE,
            snapshot TEXT NOT NULL, saved_at TEXT NOT NULL, expires_at TEXT, progress TEXT DEFAULT '{}',
            annotations TEXT DEFAULT '[]');
        CREATE TABLE IF NOT EXISTS history_start(deal_id INTEGER PRIMARY KEY, collecting_since TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS seen_free_games(provider TEXT, game_id TEXT, first_seen_at TEXT,
            PRIMARY KEY(provider,game_id));
        CREATE TABLE IF NOT EXISTS watch_state(watch_id INTEGER PRIMARY KEY, pinned INTEGER DEFAULT 0,
            muted_until TEXT, snoozed_until TEXT);
        CREATE TABLE IF NOT EXISTS watch_event_seen(watch_id INTEGER NOT NULL, event_id TEXT NOT NULL,
            recorded_at TEXT NOT NULL, PRIMARY KEY(watch_id,event_id));
        CREATE TABLE IF NOT EXISTS local_activity(id INTEGER PRIMARY KEY, watch_id INTEGER, payload TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS source_baselines(source TEXT PRIMARY KEY, initialized_at TEXT);
        CREATE TABLE IF NOT EXISTS source_cache(source TEXT PRIMARY KEY, payload TEXT, cache_valid_until TEXT,
            checking INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS heartbeats(id INTEGER PRIMARY KEY, recorded_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS feed_subscriptions(feed_url TEXT PRIMARY KEY, interval_minutes INTEGER DEFAULT 15,
            tags TEXT DEFAULT '[]', enabled INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS api_tokens(token_hash TEXT PRIMARY KEY, created_at TEXT, label TEXT);
        CREATE TABLE IF NOT EXISTS revoked_api_tokens(token_hash TEXT PRIMARY KEY, revoked_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS read_state(deal_id INTEGER PRIMARY KEY, read_at TEXT);
        CREATE TABLE IF NOT EXISTS deal_tags(deal_id INTEGER PRIMARY KEY, tags TEXT, tag_score REAL);
        CREATE TABLE IF NOT EXISTS signal_leads(id INTEGER PRIMARY KEY, name TEXT, signal TEXT,
            baseline REAL, current REAL, detected_at TEXT, reviewed_at TEXT, hit INTEGER, days_ahead REAL);
        CREATE TABLE IF NOT EXISTS aggregator_goods(id INTEGER PRIMARY KEY, url TEXT UNIQUE, title TEXT, platform TEXT);
        CREATE TABLE IF NOT EXISTS aggregator_price_history(id INTEGER PRIMARY KEY, goods_id INTEGER,
            price_date TEXT, price REAL, currency TEXT, UNIQUE(goods_id,price_date));
    """)
    for table, additions in {
        "api_tokens": {"expires_at": "TEXT"},
        "trials": {"cancel_by": "TEXT"},
        "price_protection": {"currency": "TEXT", "claim_deadline_days": "INTEGER NOT NULL DEFAULT 30"},
        "watches": {"open_on_alert": "INTEGER DEFAULT 0", "countries": "TEXT DEFAULT '[]'"},
    }.items():
        table = validate_identifier(table, {"trials", "price_protection", "watches", "api_tokens"})
        columns = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
        for name, declaration in additions.items():
            if name not in columns:
                connection.execute(f"ALTER TABLE {table} ADD COLUMN {validate_identifier(name, additions)} {declaration}")
