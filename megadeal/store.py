"""Thread-safe SQLite persistence and deal lifecycle operations."""

from datetime import datetime, timedelta, timezone
import json
import secrets
from pathlib import Path
import sqlite3
from threading import RLock

from .dedup import canonical_key, canonical_url, identity_compatible, is_duplicate
from .utils import timestamp, validate_identifier

STATUSES = ("new", "active", "expired", "dead")


REVISION_BUMP_SQL = "UPDATE meta SET value = CAST(value AS INTEGER) + 1 WHERE key = 'revision'"


class _RevisionConnection(sqlite3.Connection):
    """Fence commits from Store methods and existing private-connection callers."""

    def __exit__(self, *arguments):
        with self.store._lock:
            try:
                result = super().__exit__(*arguments)
            finally:
                self.store._revision += 1
            if arguments[0] is None:
                self.store._bump_pending = True
                self.store._bump_db_revision()
            return result

    def commit(self):
        with self.store._lock:
            try:
                result = super().commit()
            finally:
                self.store._revision += 1
            self.store._bump_pending = True
            self.store._bump_db_revision()
            return result


class Store:
    def __init__(self, database="megadeal.db", sources=None):
        if str(database) != ":memory:":
            database = Path(database).expanduser()
            database.parent.mkdir(parents=True, exist_ok=True)
            database = str(database)
        self._lock = RLock()
        self._revision = 0
        self._database = str(Path(database).resolve()) if database != ":memory:" else ":memory:"
        self._revision_connection = None
        self._bump_pending = False
        self._watch_validation_secret = secrets.token_bytes(32)
        self._connection = sqlite3.connect(database, timeout=10, check_same_thread=False,
                                          factory=_RevisionConnection)
        self._connection.store = self
        self._connection.row_factory = sqlite3.Row
        if database != ":memory:":
            # WAL lets readers proceed while a writer holds the database, so a
            # separate `python -m megadeal --once` process cannot 500 the dashboard.
            self._connection.execute("PRAGMA journal_mode=WAL")
        self._connection.create_function("casefold", 1, lambda value: (value or "").casefold(), deterministic=True)
        with self._lock, self._connection:
            self._connection.executescript("""
                CREATE TABLE IF NOT EXISTS deals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL,
                    canonical_url TEXT NOT NULL UNIQUE,
                    source TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'other',
                    method TEXT NOT NULL DEFAULT 'promo',
                    score INTEGER NOT NULL DEFAULT 0,
                    summary TEXT NOT NULL DEFAULT '',
                    raw TEXT NOT NULL DEFAULT '',
                    published_at TEXT,
                    fetched_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'new' CHECK(status IN ('new','active','expired','dead')),
                    claimed INTEGER NOT NULL DEFAULT 0,
                    favorite INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS sources (
                    name TEXT PRIMARY KEY,
                    kind TEXT NOT NULL,
                    url TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    last_ok TEXT,
                    last_error TEXT
                );
                CREATE TABLE IF NOT EXISTS preferences (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS run_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    source TEXT NOT NULL,
                    fetched INTEGER NOT NULL DEFAULT 0,
                    matched INTEGER NOT NULL DEFAULT 0,
                    errors INTEGER NOT NULL DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS deals_seen ON deals(last_seen_at);
                CREATE INDEX IF NOT EXISTS deals_date ON deals(published_at, fetched_at);
                CREATE INDEX IF NOT EXISTS run_log_source ON run_log(source, id);
                CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                INSERT INTO meta(key, value) VALUES ('revision', '0') ON CONFLICT(key) DO NOTHING;
            """)
            self._connection.executemany(
                "INSERT INTO preferences(key, value) VALUES (?, ?) ON CONFLICT(key) DO NOTHING",
                [("email_only", "0"), ("quiet_hours", ""), ("min_score", "0")],
            )
            columns = {row[1] for row in self._connection.execute("PRAGMA table_info(deals)")}
            additions = {
                "score_breakdown": "TEXT DEFAULT '{}'", "fraud_score": "REAL",
                "verdict": "TEXT DEFAULT 'usually_free'", "requirement": "TEXT DEFAULT 'unknown'",
                "verified_at": "TEXT", "evidence": "TEXT DEFAULT ''", "evidence_json": "TEXT DEFAULT '{}'",
                "clean_url": "TEXT DEFAULT ''", "canonical_key": "TEXT DEFAULT ''",
                "source_item_id": "TEXT DEFAULT ''", "valid_from": "TEXT", "valid_until": "TEXT",
                "verdict_json": "TEXT DEFAULT '{}'",
                "fingerprint": "TEXT DEFAULT ''", "price": "REAL", "currency": "TEXT",
            }
            for name, declaration in additions.items():
                if name not in columns:
                    self._connection.execute(f"ALTER TABLE deals ADD COLUMN {validate_identifier(name, additions)} {declaration}")
            self._connection.executescript("""
                CREATE INDEX IF NOT EXISTS deals_key ON deals(canonical_key);
                CREATE INDEX IF NOT EXISTS deals_fingerprint ON deals(fingerprint);
                CREATE TABLE IF NOT EXISTS trials (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, deal_id INTEGER NOT NULL, title TEXT NOT NULL,
                    claim_date TEXT, trial_end TEXT, renewal_date TEXT, price_after REAL, currency TEXT,
                    email_used TEXT, cancel_url TEXT, usage_manual TEXT, status TEXT NOT NULL DEFAULT 'active',
                    inbox_provider TEXT, inbox_address TEXT, inbox_expiry_tier TEXT,
                    inbox_auto_destroy INTEGER DEFAULT 1, roi_note TEXT, created_at TEXT NOT NULL,
                    inbox_visibility TEXT
                );
                CREATE TABLE IF NOT EXISTS trial_reminders (
                    trial_id INTEGER NOT NULL, days_before INTEGER NOT NULL, sent_at TEXT NOT NULL,
                    PRIMARY KEY(trial_id, days_before)
                );
                CREATE TABLE IF NOT EXISTS dispositions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER, source TEXT, title TEXT,
                    url TEXT, fate TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS dispositions_date ON dispositions(created_at);
                CREATE TABLE IF NOT EXISTS price_observations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, deal_id INTEGER NOT NULL, amount REAL NOT NULL,
                    currency TEXT, kind TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS prices_deal ON price_observations(deal_id, observed_at);
                CREATE TABLE IF NOT EXISTS source_memory (
                    name TEXT PRIMARY KEY, last_seen_at TEXT, last_item_key TEXT,
                    consecutive_failures INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS notifications_outbox (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, event TEXT NOT NULL, channel TEXT NOT NULL,
                    title TEXT NOT NULL, message TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
                    attempts INTEGER NOT NULL DEFAULT 0, next_retry_at TEXT, created_at TEXT NOT NULL,
                    last_error TEXT, priority TEXT NOT NULL DEFAULT 'default', dedup_key TEXT UNIQUE
                );
                CREATE TABLE IF NOT EXISTS notified_events (
                    event TEXT NOT NULL, channel TEXT NOT NULL, day TEXT NOT NULL,
                    PRIMARY KEY(event, channel, day)
                );
                CREATE TABLE IF NOT EXISTS deliveries (
                    deal_id INTEGER NOT NULL, channel TEXT NOT NULL, outbox_id INTEGER NOT NULL,
                    PRIMARY KEY(deal_id, channel)
                );
                CREATE TABLE IF NOT EXISTS posts_archive (
                    item_key TEXT PRIMARY KEY, source TEXT NOT NULL, title TEXT NOT NULL,
                    url TEXT NOT NULL, category TEXT NOT NULL, published_at TEXT,
                    fetched_at TEXT NOT NULL, payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS watches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, keywords TEXT NOT NULL,
                    target_price REAL, trigger TEXT NOT NULL, channel TEXT NOT NULL,
                    created_at TEXT NOT NULL, consent_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active'
                );
                CREATE TABLE IF NOT EXISTS watch_signing_key (
                    id INTEGER PRIMARY KEY CHECK(id=1), value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS retractions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, deal_id INTEGER NOT NULL,
                    status TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS outcomes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, deal_id INTEGER NOT NULL,
                    outcome TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS retract_deal_status AFTER UPDATE OF status ON deals
                WHEN NEW.status IN ('expired','dead') AND OLD.status != NEW.status
                BEGIN
                    INSERT INTO retractions(deal_id,status,created_at)
                    VALUES (NEW.id,NEW.status,strftime('%Y-%m-%dT%H:%M:%S+00:00','now'));
                END;
            """)
            memory_columns = {row[1] for row in self._connection.execute("PRAGMA table_info(source_memory)")}
            memory_additions = {"heal_index": "INTEGER NOT NULL DEFAULT 0", "heal_failures": "INTEGER NOT NULL DEFAULT 0",
                                "last_rotation": "TEXT", "blocked_until": "TEXT"}
            for name, declaration in memory_additions.items():
                if name not in memory_columns:
                    self._connection.execute(f"ALTER TABLE source_memory ADD COLUMN {validate_identifier(name, memory_additions)} {declaration}")
            # Round 13: temp-mail inboxes are public/shared by default. A trial
            # row records whether its claim inbox is public or private, so a
            # real account's verification mail is never routed through one.
            trial_columns = {row[1] for row in self._connection.execute("PRAGMA table_info(trials)")}
            if "inbox_visibility" not in trial_columns:
                self._connection.execute("ALTER TABLE trials ADD COLUMN inbox_visibility TEXT")
            self._connection.executescript("""
                CREATE TABLE IF NOT EXISTS vertical_items (
                    id INTEGER PRIMARY KEY, vertical TEXT NOT NULL, item_id TEXT NOT NULL,
                    title TEXT NOT NULL, url TEXT NOT NULL, license TEXT, status TEXT,
                    verified_at TEXT, payload TEXT NOT NULL, updated_at TEXT NOT NULL,
                    UNIQUE(vertical,item_id)
                );
                CREATE TABLE IF NOT EXISTS vertical_history (
                    id INTEGER PRIMARY KEY, vertical TEXT, item_id TEXT, payload TEXT, recorded_at TEXT
                );
                CREATE TABLE IF NOT EXISTS asset_ledger (
                    checksum TEXT PRIMARY KEY, url TEXT, license TEXT NOT NULL, attribution TEXT NOT NULL,
                    verified_at TEXT, source TEXT, license_expires_at TEXT, status TEXT NOT NULL DEFAULT 'active'
                );
                CREATE TABLE IF NOT EXISTS source_status (
                    source TEXT PRIMARY KEY, status TEXT NOT NULL, reason TEXT, checked_at TEXT
                );
                CREATE TABLE IF NOT EXISTS domain_watches (
                    domain TEXT PRIMARY KEY, registered_at TEXT, expires_at TEXT,
                    renewal_window_days INTEGER DEFAULT 120, status TEXT
                );
                CREATE TABLE IF NOT EXISTS proxy_checks (
                    id INTEGER PRIMARY KEY, provider TEXT NOT NULL, checked_at TEXT NOT NULL,
                    latency_ms REAL, exit_ip TEXT, works_with TEXT NOT NULL, passed INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS benefit_status (
                    id INTEGER PRIMARY KEY, offer_id TEXT NOT NULL, status TEXT NOT NULL,
                    verified_at TEXT NOT NULL, note TEXT
                );
                CREATE TABLE IF NOT EXISTS release_subscriptions (
                    owner_repo TEXT PRIMARY KEY, subscribed_at TEXT NOT NULL, etag TEXT,
                    next_check_at TEXT, status TEXT, reason TEXT
                );
                CREATE TABLE IF NOT EXISTS release_events (
                    id INTEGER PRIMARY KEY, owner_repo TEXT NOT NULL, release_id TEXT NOT NULL,
                    tag TEXT, url TEXT, published_at TEXT, payload TEXT NOT NULL,
                    UNIQUE(owner_repo,release_id)
                );
                CREATE TABLE IF NOT EXISTS price_targets (
                    vertical TEXT, item_id TEXT, target_price REAL NOT NULL, last_alert_price REAL,
                    PRIMARY KEY(vertical,item_id)
                );
                CREATE TABLE IF NOT EXISTS catalog_entries (
                    item_id TEXT PRIMARY KEY, payload TEXT NOT NULL, status TEXT, updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS catalog_changes (
                    id INTEGER PRIMARY KEY, item_id TEXT, kind TEXT, payload TEXT NOT NULL, changed_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS estate (
                    id INTEGER PRIMARY KEY, client TEXT NOT NULL, domain TEXT NOT NULL,
                    kind TEXT NOT NULL, payload TEXT NOT NULL DEFAULT '{}', UNIQUE(client,domain,kind)
                );
                CREATE TABLE IF NOT EXISTS estate_sweeps (
                    id INTEGER PRIMARY KEY, estate_id INTEGER, checked_at TEXT, payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS estate_events (
                    id INTEGER PRIMARY KEY, estate_id INTEGER, event_type TEXT NOT NULL,
                    payload TEXT NOT NULL, created_at TEXT NOT NULL, dedup_key TEXT UNIQUE
                );
                CREATE TABLE IF NOT EXISTS domain_timeline (
                    id INTEGER PRIMARY KEY, domain TEXT, event_type TEXT, event_at TEXT,
                    payload TEXT NOT NULL, UNIQUE(domain,event_type,event_at)
                );
                CREATE TABLE IF NOT EXISTS drift_events (
                    id INTEGER PRIMARY KEY, item_id TEXT, payload TEXT, created_at TEXT
                );
            """)
            self._connection.execute("INSERT INTO watch_signing_key(id,value) VALUES (1,?) ON CONFLICT(id) DO NOTHING",
                                     (secrets.token_hex(32),))
            self._watch_validation_secret = bytes.fromhex(self._connection.execute(
                "SELECT value FROM watch_signing_key WHERE id=1").fetchone()[0])
        from .batch_c_schema import migrate

        with self._lock, self._connection:
            migrate(self._connection)
        self.seed_sources(sources or [])

    @property
    def revision(self):
        with self._lock:
            return self._revision

    def db_revision(self):
        """Stored cross-process revision, or 0 when the meta table/row is absent."""
        try:
            with self._lock:
                row = self._connection.execute("SELECT value FROM meta WHERE key='revision'").fetchone()
        except sqlite3.Error:
            # Best-effort read: a corrupt or locked database must not break
            # reads; the 5 s TTL stays the backstop.
            return 0
        if row is None:
            return 0
        try:
            return int(row[0])
        except (TypeError, ValueError):
            return 0

    def _bump_db_revision(self):
        """Flush one pending stored bump after a successful commit, best-effort.

        A failure stays pending until the next successful commit. Its retry
        and the new commit coalesce into one +1, covering both writes without
        double-bumping. The plain connection avoids recursive commit hooks.
        """
        if self._database == ":memory:":
            self._bump_pending = False
            return
        if not self._bump_pending:
            return
        try:
            if self._revision_connection is None:
                self._revision_connection = sqlite3.connect(self._database, timeout=5, check_same_thread=False)
                self._revision_connection.execute("PRAGMA synchronous=NORMAL")
            connection = self._revision_connection
            connection.execute("INSERT OR IGNORE INTO meta(key, value) VALUES ('revision', '0')")
            connection.execute(REVISION_BUMP_SQL)
            connection.commit()
        except sqlite3.Error:
            # Best-effort bump: any storage error (missing table, lock,
            # corruption, I/O) must never break the commit that triggered it.
            self._close_revision_connection()
            self._bump_pending = True
        else:
            self._bump_pending = False

    def _close_revision_connection(self):
        connection = self._revision_connection
        self._revision_connection = None
        if connection is not None:
            try:
                connection.close()
            except sqlite3.Error:
                pass

    def invalidate_reads(self):
        with self._lock:
            self._revision += 1

    def query(self, sql, parameters=()):
        with self._lock:
            return [dict(row) for row in self._connection.execute(sql, parameters).fetchall()]

    @classmethod
    def dry_run_snapshot(cls, database):
        snapshot = cls(":memory:")
        path = Path(database).expanduser()
        if str(database) == ":memory:" or not path.exists():
            return snapshot
        with sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as original:
            tables = ("deals", "sources", "preferences", "source_memory")
            for table in tables:
                table = validate_identifier(table, tables)
                exists = original.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
                if not exists:
                    continue
                available = {row[1] for row in snapshot._connection.execute(f"PRAGMA table_info({table})")}
                columns = [row[1] for row in original.execute(f"PRAGMA table_info({table})") if row[1] in available]
                column_sql = ",".join(validate_identifier(column, available) for column in columns)
                snapshot._connection.executemany(f"INSERT OR REPLACE INTO {table}({column_sql}) VALUES (" + ",".join("?" for _ in columns) + ")",
                                                 original.execute(f"SELECT {column_sql} FROM {table}"))
        snapshot._connection.commit()
        return snapshot

    def execute(self, sql, parameters=()):
        with self._lock, self._connection:
            cursor = self._connection.execute(sql, parameters)
            return cursor.lastrowid

    def get_preference(self, key, default=None):
        rows = self.query("SELECT value FROM preferences WHERE key=?", (key,))
        return rows[0]["value"] if rows else default

    def set_preference(self, key, value):
        from .settings import refuse_secrets

        refuse_secrets({key: value})
        with self._lock, self._connection:
            self._connection.execute("INSERT INTO preferences(key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                                     (key, str(value)))
            if key == "email_only":
                self._connection.execute("INSERT INTO preferences(key,value) VALUES ('email_only_override','1') ON CONFLICT(key) DO UPDATE SET value='1'")

    def get_source_memory(self, name):
        rows = self.query("SELECT * FROM source_memory WHERE name=?", (name,))
        return rows[0] if rows else {"name": name, "last_seen_at": None, "last_item_key": None, "consecutive_failures": 0,
                                    "heal_index": 0, "heal_failures": 0, "last_rotation": None, "blocked_until": None}

    def set_source_memory(self, name, **fields):
        allowed = {"last_seen_at", "last_item_key", "consecutive_failures", "heal_index", "heal_failures", "last_rotation", "blocked_until"}
        if not set(fields) <= allowed:
            raise ValueError("Unknown source memory field")
        with self._lock, self._connection:
            self._connection.execute("INSERT OR IGNORE INTO source_memory(name) VALUES (?)", (name,))
            if fields:
                self._connection.execute("UPDATE source_memory SET " + ",".join(f"{validate_identifier(key, allowed)}=?" for key in fields) + " WHERE name=?",
                                         (*fields.values(), name))

    def find_duplicate(self, deal):
        canonical = canonical_url(deal.get("url"))
        key = canonical_key(deal.get("title", ""), deal.get("url"), deal.get("price"), deal.get("source_item_id"), deal.get("valid_from"), deal.get("valid_until"))
        cutoff = timestamp(datetime.now(timezone.utc) - timedelta(days=30))
        with self._lock:
            exact = self._connection.execute(
                "SELECT * FROM deals WHERE canonical_key=? OR canonical_url=? OR url=? ORDER BY id",
                (key, canonical, deal.get("url")),
            ).fetchall()
            recent = self._connection.execute(
                "SELECT * FROM deals WHERE last_seen_at>=? ORDER BY last_seen_at DESC,id DESC LIMIT 2000", (cutoff,)
            ).fetchall()
            # Fingerprints widen candidate retrieval only. The established
            # canonical/identity/title checks still decide actual insertion.
            candidates = self.find_fingerprint_matches(deal)
            for row in [*exact, *recent, *candidates]:
                previous = dict(row)
                if not identity_compatible(deal, previous):
                    continue
                previous["canonical_url"] = canonical_url(previous["url"])
                if previous.get("canonical_key") == key or is_duplicate(deal.get("title", ""), deal.get("url", ""), [previous]):
                    return previous
        return None

    def find_fingerprint_matches(self, deal):
        from .fingerprints import product_fingerprint

        key = product_fingerprint(deal.get("title", ""), deal.get("url", ""), deal.get("price"))["key"]
        return self.query("SELECT * FROM deals WHERE fingerprint=? ORDER BY id", (key,)) if key else []

    def seed_sources(self, sources):
        with self._lock, self._connection:
            self._connection.executemany(
                """INSERT INTO sources(name, kind, url, enabled) VALUES (?, ?, ?, ?)
                   ON CONFLICT(name) DO UPDATE SET kind=excluded.kind, url=excluded.url""",
                [(source["name"], source["kind"], source["url"], int(source.get("enabled", True)))
                 for source in sources],
            )

    def upsert_deal(self, deal):
        from .fingerprints import product_fingerprint

        canonical = canonical_url(deal.get("url"))
        if not canonical or not isinstance(deal.get("title"), str) or not deal["title"].strip():
            raise ValueError("A deal needs a title and a valid HTTP(S) URL")
        now = timestamp()
        with self._lock, self._connection:
            duplicate = self.find_duplicate(deal)
            if duplicate is not None:
                self._connection.execute(
                    "UPDATE deals SET last_seen_at=?, canonical_key=CASE WHEN canonical_key='' THEN ? ELSE canonical_key END, "
                    "fingerprint=CASE WHEN fingerprint='' THEN ? ELSE fingerprint END, "
                    "status=CASE WHEN status='new' THEN 'active' ELSE status END WHERE id=?",
                    (now, canonical_key(duplicate["title"], duplicate["url"], source_item_id=duplicate.get("source_item_id"),
                                        valid_from=duplicate.get("valid_from"), valid_until=duplicate.get("valid_until")),
                     product_fingerprint(duplicate["title"], duplicate["url"])["key"], duplicate["id"])
                )
                return False
            if self._connection.execute("SELECT 1 FROM deals WHERE canonical_url=?", (canonical,)).fetchone():
                identity = "|".join(str(deal.get(field) or "") for field in ("source_item_id", "valid_from", "valid_until"))
                canonical += "#megadeal-identity=" + canonical_key("", deal["url"], source_item_id=identity)
            cursor = self._connection.execute(
                """INSERT INTO deals(title, url, canonical_url, source, category, method, score,
                                     summary, raw, published_at, fetched_at, last_seen_at, status, claimed, favorite)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(canonical_url) DO NOTHING""",
                (deal["title"].strip(), deal["url"], canonical, deal["source"],
                 deal.get("category", "other"), deal.get("method", "promo"), deal.get("score", 0),
                 deal.get("summary") or "", deal.get("raw", deal.get("snippet")) or "",
                 timestamp(deal["published_at"]) if deal.get("published_at") is not None else None,
                 timestamp(deal.get("fetched_at")) or now, timestamp(deal.get("last_seen_at")) or now,
                 deal.get("status", "new"), int(bool(deal.get("claimed", False))),
                 int(bool(deal.get("favorite", False)))),
            )
            if cursor.rowcount == 0:
                self._connection.execute(
                    "UPDATE deals SET last_seen_at=?, status=CASE WHEN status='new' THEN 'active' ELSE status END "
                    "WHERE canonical_url=?", (now, canonical)
                )
            else:
                extra_fields = (
                    "score_breakdown", "fraud_score", "verdict", "requirement", "verified_at", "evidence",
                    "evidence_json", "source_item_id", "valid_from", "valid_until", "verdict_json", "price", "currency",
                    "clean_url", "canonical_key", "fingerprint")
                extras = {name: deal[name] for name in extra_fields if name in deal}
                from .linkclean import clean_url

                extras["clean_url"] = deal.get("clean_url") or clean_url(deal["url"])
                extras["canonical_key"] = canonical_key(deal["title"], deal["url"], deal.get("price"), deal.get("source_item_id"), deal.get("valid_from"), deal.get("valid_until"))
                extras["fingerprint"] = product_fingerprint(deal["title"], deal["url"], deal.get("price"))["key"]
                values = [json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value for value in extras.values()]
                self._connection.execute("UPDATE deals SET " + ",".join(f"{validate_identifier(name, extra_fields)}=?" for name in extras) + " WHERE id=?",
                                         (*values, cursor.lastrowid))
            return cursor.rowcount == 1

    def _where(self, filters):
        clauses, parameters = [], []
        for key in ("category", "source", "status", "verdict"):
            if filters.get(key):
                clauses.append(f"{validate_identifier(key, {'category', 'source', 'status', 'verdict'})} = ?")
                parameters.append(filters[key])
        if filters.get("email_only") is True:
            clauses.append("requirement='email_only'")
        elif filters.get("email_only") is False:
            clauses.append("requirement!='email_only'")
        query = filters.get("query") or filters.get("q")
        if query:
            clauses.append("instr(casefold(title || ' ' || summary), ?) > 0")
            parameters.append(query.casefold())
        if filters.get("free_only"):
            clauses.append("method = 'free'")
        if filters.get("min_score") is not None:
            clauses.append("score >= ?")
            parameters.append(filters["min_score"])
        return (" WHERE " + " AND ".join(clauses) if clauses else ""), parameters

    def list_deals(self, filters=None, **kwargs):
        options = {**(filters or {}), **kwargs}
        where, parameters = self._where(options)
        sort = options.get("sort", "date")
        if sort not in {"score", "date"}:
            raise ValueError("sort must be score or date")
        order = ("score DESC, " if sort == "score" else "") + "COALESCE(published_at, fetched_at) DESC, id DESC"
        parameters.extend((max(1, int(options.get("limit", 50))), max(0, int(options.get("offset", 0)))))
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM deals" + where + " ORDER BY " + order + " LIMIT ? OFFSET ?", parameters
            ).fetchall()
        return [dict(row) for row in rows]

    def count_deals(self, filters=None, **kwargs):
        where, parameters = self._where({**(filters or {}), **kwargs})
        with self._lock:
            return self._connection.execute("SELECT count(*) FROM deals" + where, parameters).fetchone()[0]

    def get_deal(self, deal_id):
        with self._lock:
            row = self._connection.execute("SELECT * FROM deals WHERE id=?", (deal_id,)).fetchone()
        return dict(row) if row else None

    def _set_flag(self, deal_id, field, enabled):
        field = validate_identifier(field, {"claimed", "favorite"})
        with self._lock, self._connection:
            cursor = self._connection.execute(f"UPDATE deals SET {field}=? WHERE id=?", (int(enabled), deal_id))
            return cursor.rowcount == 1

    def set_claimed(self, deal_id, claimed):
        return self._set_flag(deal_id, "claimed", claimed)

    def set_favorite(self, deal_id, favorite):
        return self._set_flag(deal_id, "favorite", favorite)

    def list_sources(self):
        with self._lock:
            rows = self._connection.execute("SELECT * FROM sources ORDER BY name").fetchall()
        return [dict(row) for row in rows]

    def set_source_enabled(self, name, enabled):
        with self._lock, self._connection:
            cursor = self._connection.execute("UPDATE sources SET enabled=? WHERE name=?", (int(enabled), name))
            return cursor.rowcount == 1

    def toggle_source(self, name):
        with self._lock, self._connection:
            cursor = self._connection.execute("UPDATE sources SET enabled=1-enabled WHERE name=?", (name,))
            if cursor.rowcount == 0:
                return None
            return dict(self._connection.execute("SELECT * FROM sources WHERE name=?", (name,)).fetchone())

    def update_source_status(self, name, ok, error=None):
        with self._lock, self._connection:
            if ok:
                self._connection.execute("UPDATE sources SET last_ok=?, last_error=NULL WHERE name=?", (timestamp(), name))
            else:
                self._connection.execute("UPDATE sources SET last_error=? WHERE name=?", (str(error or "Fetch failed"), name))

    def log_run_start(self, source):
        with self._lock, self._connection:
            return self._connection.execute(
                "INSERT INTO run_log(started_at, source) VALUES (?, ?)", (timestamp(), source)
            ).lastrowid

    def log_run_finish(self, run_id, fetched, matched, errors):
        with self._lock, self._connection:
            self._connection.execute(
                "UPDATE run_log SET finished_at=?, fetched=?, matched=?, errors=? WHERE id=?",
                (timestamp(), fetched, matched, errors, run_id),
            )

    def list_run_log(self, limit=100):
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM run_log ORDER BY id DESC LIMIT ?", (max(1, int(limit)),)
            ).fetchall()
        return [dict(row) for row in rows]

    def latest_runs(self):
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM run_log WHERE id IN (SELECT max(id) FROM run_log GROUP BY source)"
            ).fetchall()
        return {row["source"]: dict(row) for row in rows}

    def todays_best(self, limit=8, hours=24):
        now = datetime.now(timezone.utc)
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM deals WHERE COALESCE(published_at, fetched_at) BETWEEN ? AND ? "
                "AND status IN ('new', 'active') ORDER BY score DESC, COALESCE(published_at, fetched_at) DESC, id DESC LIMIT ?",
                (timestamp(now - timedelta(hours=hours)), timestamp(now), max(1, int(limit))),
            ).fetchall()
        return [dict(row) for row in rows]

    def mark_stale(self, expire_days):
        if expire_days <= 0:
            raise ValueError("expire_days must be positive")
        now = datetime.now(timezone.utc)
        with self._lock, self._connection:
            expired = self._connection.execute(
                "UPDATE deals SET status='expired' WHERE status='active' AND last_seen_at < ?",
                (timestamp(now - timedelta(days=expire_days)),),
            ).rowcount
            dead = self._connection.execute(
                "UPDATE deals SET status='dead' WHERE status='expired' AND last_seen_at < ?",
                (timestamp(now - timedelta(days=2 * expire_days)),),
            ).rowcount
        return {"expired": expired, "dead": dead}

    def stats(self):
        midnight = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        with self._lock:
            counts = dict(self._connection.execute(
                "SELECT count(*) AS total_deals, "
                "COALESCE(sum(fetched_at >= ?), 0) AS new_today, "
                "COALESCE(sum(status='active'), 0) AS active FROM deals", (timestamp(midnight),)
            ).fetchone())
            sources = dict(self._connection.execute(
                "SELECT COALESCE(sum(enabled=1 AND last_ok IS NOT NULL AND last_error IS NULL), 0) AS sources_ok, "
                "COALESCE(sum(enabled=1 AND last_error IS NOT NULL), 0) AS sources_failing FROM sources"
            ).fetchone())
            last_poll = self._connection.execute("SELECT max(COALESCE(finished_at, started_at)) FROM run_log").fetchone()[0]
        return {**counts, **sources, "last_poll": last_poll}

    def close(self):
        with self._lock:
            self._connection.close()
            self._close_revision_connection()

    def __enter__(self):
        return self

    def __exit__(self, exception_type, exception, traceback):
        self.close()
