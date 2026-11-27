"""Stable machine-readable errors for additive REST and agent surfaces."""

from enum import StrEnum


class ErrorCode(StrEnum):
    AUTH_REQUIRED = "auth_required"
    SHOP_NOT_TRACKABLE = "shop_not_trackable"
    REQUEST_FAILED = "request_failed"
    RATE_LIMITED = "rate_limited"
    NOT_FOUND = "not_found"
    INTERNAL = "internal"


def error_result(code, detail):
    return {"ok": False, "error": {"code": ErrorCode(code).value, "detail": str(detail)}}
