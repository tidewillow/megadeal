"""Map-first eligibility; students consume, verifiers review, providers submit."""

from .verticals_hosting import record_benefit_status


def badge(entry):
    return "verified" if entry.get("verified_at") and entry.get("verified_by") else "community"


def eligible(entry, region):
    regions = {value.upper() for value in entry.get("eligible_regions", [])}
    return "GLOBAL" in regions or region.upper() in regions
