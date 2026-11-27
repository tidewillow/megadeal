# Serverless reminder shape (pseudocode, not runnable)

A Workers-shaped free-tier option can avoid a VPS: scheduled trigger → private
KV read → local rule evaluation → configured notification channel. SQLite
megadeal is not directly deployable as a Workers Python service. KV and
notification adapters would need a separate implementation and testing.

```text
PSEUDOCODE ONLY
on_scheduled_trigger(now):
    records = private_kv.read("manual-subscriptions")
    for reminder in due_cancel_by_records(records, now):
        if not private_kv.has(reminder.idempotency_key):
            delivery = configured_channel.send(reminder)
            if delivery.succeeded:
                private_kv.put(reminder.idempotency_key)
```

No bank/email access, claims, purchases, credentials-in-backups or hosted
accounts. Put channel credentials in platform Secrets, not KV payloads or git.
Free plans have quotas and can change; this batch has not verified live limits.
