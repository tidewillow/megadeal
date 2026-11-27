"""Claim-friction heuristics: fields 2 points/0.5 min, screens 4/1,
card upfront 25/3, real name 15/2, app 15/4, phone 15/2.
Fields/screens represent claim steps; card/name add risk friction.
These are estimates, not a timing study. Missing signals remain unknown.
"""

import math


def effort_score(deal_or_signals):
    signals = deal_or_signals.get("signals", deal_or_signals)
    breakdown, points, minutes = [], 0, 0.0
    for field, weight, duration, label in (
        ("fields", 2, .5, "form fields"), ("screens", 4, 1, "screens"),
        ("card_upfront", 25, 3, "a card upfront"), ("real_name", 15, 2, "your real name"),
        ("app_required", 15, 4, "an app installation"), ("phone_verify", 15, 2, "phone verification"),
    ):
        count = signals.get(field, 0)
        if field in {"fields", "screens"}:
            if type(count) is not int or count < 0:
                raise ValueError("fields/screens must be nonnegative integers")
        elif type(count) not in (bool, int) or count not in (False, True):
            raise ValueError(field + " must be boolean")
        if count:
            points += count * weight
            minutes += count * duration
            breakdown.append(f"{count} {label}" if field in {"fields", "screens"} else label)
    return {"score": min(100, points), "minutes_estimate": minutes,
            "friction_breakdown": breakdown, "signals_provided": any(key in signals for key in (
                "fields", "screens", "card_upfront", "real_name", "app_required", "phone_verify"))}


def net_value(value, minutes, hourly_rate, risk_penalty):
    if any(type(number) not in (int, float) or not math.isfinite(number)
           for number in (value, minutes, hourly_rate, risk_penalty)):
        raise ValueError("finite numbers required")
    return value - minutes / 60 * hourly_rate - risk_penalty


def friction_text(result, lang="en"):
    from .i18n import t

    if not result.get("signals_provided", True):
        return t("effort_unknown", lang)
    parts = []
    exact = {"a card upfront": "effort_card", "your real name": "effort_name",
             "an app installation": "effort_app", "phone verification": "effort_phone"}
    for detail in result["friction_breakdown"]:
        if detail in exact:
            parts.append(t(exact[detail], lang))
        elif detail.endswith(" form fields"):
            parts.append(t("effort_fields", lang).format(count=detail.split()[0]))
        elif detail.endswith(" screens"):
            parts.append(t("effort_screens", lang).format(count=detail.split()[0]))
        else:
            raise KeyError("Unknown friction template")
    details = ("、" if lang == "zh" else ", ").join(parts) or t("effort_none", lang)
    return t("effort_text", lang).format(minutes=f"{result['minutes_estimate']:g}", details=details)
