"""Manual claim → manage-with-a-panel flow; no automated account creation."""

from .readonly import ensure_writable


def record_benefit_status(store, offer_id, status, verified_at, note=""):
    ensure_writable()
    if status not in {"active", "changed", "discontinued"} or not verified_at:
        raise ValueError("status and verification date required")
    store.execute("INSERT INTO benefit_status(offer_id,status,verified_at,note) VALUES (?,?,?,?)",
                  (offer_id, status, verified_at, note))
    return {"offer_id": offer_id, "status": status, "verified_at": verified_at, "note": note}


def claim_flow(entry):
    return {"claim_steps": entry["claim_steps"], "panel_url": entry["panel_url"], "limits": entry["limits"],
            "catch": entry.get("catch", "Review official terms before claiming.")}
