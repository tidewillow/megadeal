"""Apprise-shaped HTTP fan-out with a persistent, capped-retry outbox."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import logging
import os
from urllib.parse import quote, unquote, urlsplit

import requests

from .utils import parse_date, safe_url, timestamp
from .public_http import fetch_public

logger = logging.getLogger(__name__)


def mask_secret(value):
    return "[REDACTED]" if value else ""


def in_quiet_hours(now, quiet_hours):
    if not quiet_hours:
        return False
    try:
        start, end = quiet_hours.split("-")
        current = (parse_date(now) or datetime.now(timezone.utc)).strftime("%H:%M")
        return start <= current < end if start < end else current >= start or current < end if start > end else False
    except (ValueError, AttributeError):
        return False


class _Channel:
    kind = "webhook"

    def _post(self, url, **kwargs):
        try:
            response = fetch_public(url, method="POST", timeout=10, follow_redirects=False, **kwargs)
            response.raise_for_status()
            return 200 <= response.status_code < 300
        except Exception:
            logger.warning("Notification delivery failed (%s)", self.kind)
            return False


class NtfyChannel(_Channel):
    kind = "ntfy"

    def __init__(self, server="https://ntfy.sh", topic="", token=None):
        self.server, self.topic, self.token = server.rstrip("/"), topic, token

    def send(self, title, message, priority="default"):
        headers = {"Title": title.encode("utf-8").decode("latin-1"), "Priority": "5" if priority == "critical" else "3", "Tags": "gift"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        return self._post(self.server + "/" + quote(self.topic, safe=""), headers=headers, data=message.encode("utf-8"))


class TelegramChannel(_Channel):
    kind = "tgbot"

    def __init__(self, bot_token, chat_id):
        self.bot_token, self.chat_id = bot_token, chat_id

    def send(self, title, message, priority="default"):
        return self._post("https://api.telegram.org/bot" + self.bot_token + "/sendMessage",
                          json={"chat_id": self.chat_id, "text": title + "\n" + message,
                                "disable_notification": priority != "critical"})


class BarkChannel(_Channel):
    kind = "bark"

    def __init__(self, server, key):
        self.server, self.key = server.rstrip("/"), key

    def send(self, title, message, priority="default"):
        return self._post(self.server + "/" + "/".join(quote(value, safe="") for value in (self.key, title, message)),
                          json={"level": "critical" if priority == "critical" else "active"})


class WebhookChannel(_Channel):
    def __init__(self, url):
        self.url = url

    def send(self, title, message, priority="default"):
        return self._post(self.url, json={"title": title, "message": message, "priority": priority})


def enqueue(store, event, channel, title, message, priority="default", dedup_key=None):
    with store._lock, store._connection:
        cursor = store._connection.execute(
            "INSERT OR IGNORE INTO notifications_outbox(event,channel,title,message,priority,created_at,dedup_key) VALUES (?,?,?,?,?,?,?)",
            (event, channel, title, message, priority, timestamp(), dedup_key))
        if cursor.rowcount:
            return cursor.lastrowid
        row = store._connection.execute("SELECT id FROM notifications_outbox WHERE dedup_key=?", (dedup_key,)).fetchone()
        return row[0] if row else None


def flush_outbox(store, router, max_attempts=3):
    counts = {"sent": 0, "failed": 0, "pending": 0}
    if not router.channels:
        return counts
    now = datetime.now(timezone.utc)
    quiet = in_quiet_hours(now, router.config.get("quiet_hours", "23:00-07:00"))
    with store._lock:
        rows = store.query("SELECT * FROM notifications_outbox WHERE status='pending' AND (next_retry_at IS NULL OR next_retry_at<=?) ORDER BY id", (timestamp(now),))
        for row in rows:
            channel = router.channels.get(row["channel"])
            if not router.config.get("notify", {}).get("events", {}).get(row["event"], True):
                continue
            if channel is None or (quiet and (row["priority"] != "critical" or channel.kind != "bark")):
                continue
            try:
                sent = channel.send(row["title"], row["message"], row["priority"])
            except Exception:
                sent = False
            attempts = row["attempts"] + 1
            status = "sent" if sent else "failed" if attempts >= max_attempts else "pending"
            retry = timestamp(now + timedelta(seconds=60 * 2 ** attempts)) if status == "pending" else None
            store.execute("UPDATE notifications_outbox SET status=?,attempts=?,next_retry_at=?,last_error=? WHERE id=?",
                          (status, attempts, retry, None if sent else "Delivery failed; credentials redacted", row["id"]))
            counts[status] += 1
    return counts


class NotifyRouter:
    def __init__(self, channels=None, store=None, config=None):
        self.channels = channels or {}
        self.store = store
        self.config = config or {}

    @property
    def language(self):
        from .i18n import stored_language

        return stored_language(self.store, self.config)

    @classmethod
    def from_config(cls, config, store=None):
        router = cls(store=store, config=config)
        if not config.get("notify", {}).get("enabled", True):
            return router

        def add(channel, identity):
            router.channels[channel.kind + ":" + sha256(identity.encode()).hexdigest()[:24]] = channel

        for target in config.get("notify", {}).get("targets", []):
            try:
                parsed = urlsplit(target)
                scheme, path = parsed.scheme, unquote(parsed.path.lstrip("/"))
                if scheme == "ntfy" and parsed.netloc and path:
                    add(NtfyChannel("https://" + parsed.netloc, path, os.environ.get("MEGADEAL_NTFY_TOKEN")), target)
                elif scheme == "tgbot":
                    token = os.environ.get(parsed.netloc, "")
                    chat = os.environ.get(path, "")
                    if token and chat:
                        add(TelegramChannel(token, chat), scheme + ":" + chat)
                elif scheme == "bark" and parsed.netloc:
                    key = os.environ.get(path, "")
                    if key:
                        add(BarkChannel("https://" + parsed.netloc, key), scheme + ":" + parsed.netloc + key)
                elif scheme == "webhook" and safe_url(target[len("webhook://"):]):
                    add(WebhookChannel(target[len("webhook://"):]), target)
                else:
                    logger.warning("Skipping unsupported notification target (details redacted)")
            except Exception:
                logger.warning("Skipping invalid notification target (details redacted)")
        topic = os.environ.get("MEGADEAL_NTFY_TOPIC")
        if topic:
            server = os.environ.get("MEGADEAL_NTFY_SERVER", "https://ntfy.sh")
            if safe_url(server):
                add(NtfyChannel(server, topic, os.environ.get("MEGADEAL_NTFY_TOKEN")), "ntfy://" + urlsplit(server).netloc + "/" + topic)
        token, chat = os.environ.get("MEGADEAL_TELEGRAM_BOT_TOKEN"), os.environ.get("MEGADEAL_TELEGRAM_CHAT_ID")
        if token and chat:
            add(TelegramChannel(token, chat), "tgbot:" + chat)
        server, key = os.environ.get("MEGADEAL_BARK_SERVER"), os.environ.get("MEGADEAL_BARK_KEY")
        if server and key and safe_url(server):
            add(BarkChannel(server, key), "bark:" + urlsplit(server).netloc + key)
        return router

    def notify(self, event, title, message, priority="default", dedup_key=None, deal_ids=None):
        from .i18n import STRINGS, t

        language = self.language
        if event == "test" and title in {"megadeal test", STRINGS["test_title"]["en"]}:
            title = t("test_title", language)
            if message in {"Explicit test notification", STRINGS["test_message"]["en"]}:
                message = t("test_message", language)
        elif event == "source_down" and title == STRINGS["source_down_title"]["en"]:
            title = t("source_down_title", language)
            suffix = " failed to fetch; other sources continue."
            if message.endswith(suffix):
                message = t("source_down_message", language).format(source=message[:-len(suffix)])
        if not self.store:
            return {"fate": "no_channel", "reason": "No shared store supplied", "outbox_ids": []}
        if not self.config.get("notify", {}).get("enabled", True) or not self.config.get("notify", {}).get("events", {}).get(event, True):
            return {"fate": "no_channel", "reason": "Notification event disabled", "outbox_ids": []}
        if not self.channels:
            return {"fate": "no_channel", "reason": "No channels configured", "outbox_ids": []}
        ids = []
        quiet = in_quiet_hours(datetime.now(timezone.utc), self.config.get("quiet_hours", "23:00-07:00"))
        with self.store._lock:
            for name in self.channels:
                candidates = list(deal_ids or [])
                if candidates:
                    candidates = [deal_id for deal_id in candidates if not self.store.query(
                        "SELECT 1 FROM deliveries WHERE deal_id=? AND channel=?", (deal_id, name))]
                    if not candidates:
                        continue
                event_key = f"{dedup_key}:{name}" if dedup_key else None
                channel_message = message
                if deal_ids:
                    excluded = set(deal_ids) - set(candidates)
                    for deal_id in excluded:
                        deal = self.store.get_deal(deal_id)
                        if deal:
                            url = deal.get("clean_url") or deal["url"]
                            channel_message = "\n".join(line for line in channel_message.splitlines() if url not in line)
                outbox_id = enqueue(self.store, event, name, title, channel_message, priority, event_key)
                if outbox_id:
                    ids.append(outbox_id)
                    for deal_id in candidates:
                        self.store.execute("INSERT OR IGNORE INTO deliveries(deal_id,channel,outbox_id) VALUES (?,?,?)",
                                           (deal_id, name, outbox_id))
            flush_outbox(self.store, self)
        statuses = [self.store.query("SELECT status FROM notifications_outbox WHERE id=?", (row_id,))[0]["status"] for row_id in ids]
        fate = ("quiet_hours" if quiet and (priority != "critical" or not any(channel.kind == "bark" for channel in self.channels.values()))
                else "pushed" if quiet and priority == "critical" and "sent" in statuses
                else "pushed" if statuses and all(status == "sent" for status in statuses)
                else "push_failed" if statuses else "no_channel")
        return {"fate": fate, "reason": {"quiet_hours": "Queued until quiet hours end", "pushed": "Delivered to configured targets",
                                        "push_failed": "Delivery pending retry or failed", "no_channel": "Already enqueued for all targets"}[fate],
                "outbox_ids": ids}


def send_webhook(target, title, message):
    """Sign the exact raw bytes; credentials and payload never enter logs."""
    import hmac
    import json

    if not target:
        return None
    options = resolve_target(target)
    if not safe_url(options.get("url")):
        return False
    body = json.dumps({"title": title, "message": message}, separators=(",", ":"), ensure_ascii=False).encode()
    secret = options.get("webhook_secret") or os.environ.get("MEGADEAL_WEBHOOK_SECRET")
    headers = {"Content-Type": "application/json"}
    if secret:
        headers["X-RepoWatch-Signature"] = "sha256=" + hmac.new(secret.encode(), body, sha256).hexdigest()
    else:
        logger.warning("Webhook sent unsigned: no webhook_secret configured")
    return _Channel()._post(options["url"], data=body, headers=headers)


def _channel_post(target, payload):
    if not target:
        return None
    url = resolve_target(target).get("url")
    return _Channel()._post(url, json=payload) if safe_url(url) else False


def send_telegram(target, title, message):
    if not target:
        return None
    token = os.environ.get(target.get("token_env", "MEGADEAL_TELEGRAM_BOT_TOKEN"))
    chat_id = target.get("chat_id") or os.environ.get(target.get("chat_env", "MEGADEAL_TELEGRAM_CHAT_ID"))
    return TelegramChannel(token, chat_id).send(title, message) if token and chat_id else None


def send_notifyx(target, title, message):
    return _channel_post(target, {"title": title, "content": message})


def send_wecom(target, title, message):
    return _channel_post(target, {"msgtype": "text", "text": {"content": title + "\n" + message}})


def send_dingtalk(target, title, message):
    return _channel_post(target, {"msgtype": "text", "text": {"content": title + "\n" + message}})


def send_feishu(target, title, message):
    return _channel_post(target, {"msg_type": "text", "content": {"text": title + "\n" + message}})


def send_bark(target, title, message):
    return _channel_post(target, {"title": title, "body": message})


def send_serverchan(target, title, message):
    if not target:
        return None
    url = resolve_target(target).get("url")
    return _Channel()._post(url, data={"title": title, "desp": message}) if safe_url(url) else False


def send_discord(target, title, message):
    return _channel_post(target, {"content": title + "\n" + message})


def send_pushplus(target, title, message):
    if not target:
        return None
    token = os.environ.get(target.get("token_env", "MEGADEAL_PUSHPLUS_TOKEN"))
    if not token:
        return None
    return _channel_post(target, {"token": token, "title": title, "content": message})


def send_smtp(target, title, message):
    """SMTP transport needs explicit config; app password comes from env only."""
    from email.message import EmailMessage
    import smtplib
    import ssl

    host = os.environ.get("MEGADEAL_SMTP_HOST")
    if not target or not host:
        return None
    recipient = target.get("email") if isinstance(target, dict) else target
    sender = os.environ.get("MEGADEAL_SMTP_FROM")
    if not sender or any("\n" in value or "\r" in value for value in (recipient, sender, title)):
        return False
    mail = EmailMessage()
    mail["Subject"], mail["From"], mail["To"] = title, sender, recipient
    mail.set_content(message)
    try:
        with smtplib.SMTP(host, int(os.environ.get("MEGADEAL_SMTP_PORT", "587")), timeout=10) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            username, password = os.environ.get("MEGADEAL_SMTP_USER"), os.environ.get("MEGADEAL_SMTP_PASSWORD")
            if username and password:
                smtp.login(username, password)
            smtp.send_message(mail)
        return True
    except Exception:
        logger.warning("SMTP delivery failed; credentials redacted")
        return False


def send_email(target, title, message):
    return send_smtp(target, title, message)


def send_slack(target, title, message):
    return _channel_post(target, {"text": title + "\n" + message})


def send_mattermost(target, title, message):
    return send_slack(target, title, message)


def send_pushover(target, title, message):
    if not target:
        return None
    token, user = os.environ.get(target.get("token_env", "MEGADEAL_PUSHOVER_TOKEN")), os.environ.get(target.get("user_env", "MEGADEAL_PUSHOVER_USER"))
    return _Channel()._post(target["url"], data={"token": token, "user": user, "title": title, "message": message}) if token and user and safe_url(target.get("url")) else None


def reminder_router(config, store):
    """Add configured adapters to the existing outbox router, without fallback."""
    from types import SimpleNamespace

    router = NotifyRouter.from_config(config, store)
    if not config.get("notify", {}).get("enabled", True):
        return router
    adapters = {name: globals()["send_" + name] for name in (
        "telegram", "notifyx", "webhook", "wecom", "dingtalk", "email", "bark", "serverchan", "discord", "pushplus", "feishu", "slack", "mattermost", "pushover")}
    for name, target in config.get("reminder_targets", {}).items():
        if target and name in adapters:
            function = adapters[name]
            if name == "webhook":
                target = {**resolve_target(target), "webhook_secret": config.get("webhook_secret")}
            router.channels["reminder:" + name] = SimpleNamespace(kind=name, send=lambda title, message, priority="default", function=function, target=target: function(target, title, message))
    for name, channel in list(router.channels.items()):
        if isinstance(channel, WebhookChannel):
            target = {"url": channel.url, "webhook_secret": config.get("webhook_secret")}
            router.channels[name] = SimpleNamespace(kind="webhook", send=lambda title, message, priority="default", target=target: send_webhook(target, title, message))
    return router


def resolve_target(target):
    options = {"url": target} if isinstance(target, str) else dict(target or {})
    if options.get("url_env"):
        options["url"] = os.environ.get(options["url_env"], "")
    return options


def hot_alert(events, n, minutes, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    return sum(bool(parse_date(event.get("created_at")) and current - timedelta(minutes=minutes) <= parse_date(event["created_at"]) <= current) for event in events) >= n


def revived_alert(item, quiet_days, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    last = parse_date(item.get("last_activity_at"))
    return bool(last and current - last >= timedelta(days=quiet_days))


def no_reply_reminder(item, hours=24, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    created = parse_date(item.get("created_at"))
    return bool(created and not item.get("replied_at") and current - created >= timedelta(hours=hours))


def report_due(schedule, now, tz):
    from zoneinfo import ZoneInfo

    local = parse_date(now).astimezone(ZoneInfo(tz))
    if local.hour != schedule.get("hour", 9):
        return False
    last = parse_date(schedule.get("last_sent_at"))
    if last and last.astimezone(ZoneInfo(tz)).date() == local.date():
        return False
    period = schedule.get("period", "daily")
    return period == "daily" or period == "weekly" and local.weekday() == schedule.get("weekday", 0) or period == "monthly" and local.day == schedule.get("day", 1)


def hash_ip(ip, salt=None):
    import hmac

    salt = salt or os.environ.get("MEGADEAL_IP_HASH_SALT")
    if not salt:
        raise ValueError("Per-install IP hash salt required; raw IP is never stored")
    return hmac.new(salt.encode(), ip.encode(), sha256).hexdigest()


def batch_notify(events):
    return {"title": f"{len(events)} new events", "message": "\n\n".join(event.get("title", "") + "\n" + event.get("url", "") + "\n" + event.get("summary", "") for event in events), "count": len(events)}


def resolve_latest_version(releases, tags, image=False):
    import re

    releases = [row for row in releases if not row.get("draft") and not row.get("prerelease")]
    if releases:
        return max(releases, key=lambda row: row.get("published_at", "")).get("tag_name")
    tags = sorted(tags, key=lambda row: row.get("updated_at", ""), reverse=True)[:100]
    tags = [row for row in tags if row.get("name", "").lower() not in {"latest", "stable"}]
    if image:
        tags = [row for row in tags if re.fullmatch(r"v?\d+(?:\.\d+)*", row["name"])]
        return max(tags, key=lambda row: tuple(map(int, row["name"].lstrip("v").split("."))))["name"] if tags else None
    return tags[0]["name"] if tags else None


def sms_via_email_gateway(carrier, number, message):
    gateways = {"att": "txt.att.net", "verizon": "vtext.com", "tmobile": "tmomail.net"}
    if carrier not in gateways or not number.isdigit() or not 10 <= len(number) <= 15:
        raise ValueError("Known carrier and 10–15 digits required")
    address = number + "@" + gateways[carrier]
    return {"address": address, "sent": send_email(address, "megadeal alert", message),
            "warning": "Carrier gateways may be unavailable or incur carrier charges"}


def signed_router(config, store):
    """Preserve the existing target selection while signing webhook deliveries."""
    from types import SimpleNamespace

    router = NotifyRouter.from_config(config, store)
    for name, channel in list(router.channels.items()):
        if isinstance(channel, WebhookChannel):
            target = {"url": channel.url, "webhook_secret": config.get("webhook_secret")}
            router.channels[name] = SimpleNamespace(
                kind="webhook", send=lambda title, message, priority="default", target=target:
                send_webhook(target, title, message))
    return router
