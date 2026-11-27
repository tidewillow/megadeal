"""Apply → monitor → renew → notify ledger; never buys or renews certificates."""

from .expiry import expiry_state, warning_tier


def certificate_state(entry, today=None):
    return {"status": expiry_state(entry, today), "reminder_days": warning_tier(entry, today),
            "lifecycle": ["apply manually", "monitor", "renew manually", "notify"]}
