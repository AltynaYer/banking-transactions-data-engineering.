"""Shared business contract and standard-library reference rules."""
from datetime import datetime
import re
from banking.generate import CHANNELS

MAX_CENTS = 100_000_000_000
MAX_VERSION = 2_147_483_647
TS_PATTERN = r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}$"
INT_PATTERN = r"^[0-9]+$"
EVENT_PATTERN = r"^[A-Za-z0-9_-]+$"


def valid_integer(value, maximum):
    return bool(re.fullmatch(INT_PATTERN, value or "")) and 0 < int(value) <= maximum


def reason(row):
    if not re.fullmatch(EVENT_PATTERN, row["transaction_id"] or ""):
        return "INVALID_TRANSACTION_ID"
    if not valid_integer(row["version"], MAX_VERSION):
        return "INVALID_VERSION"
    try:
        assert re.fullmatch(TS_PATTERN, row["event_time"] or "")
        datetime.fromisoformat(row["event_time"])
    except (ValueError, AssertionError):
        return "INVALID_EVENT_TIME"
    if not re.fullmatch(EVENT_PATTERN, row["customer_id"] or ""):
        return "INVALID_CUSTOMER_ID"
    if row["channel"] not in CHANNELS:
        return "INVALID_CHANNEL"
    if row["direction"] not in ("DEBIT", "CREDIT"):
        return "INVALID_DIRECTION"
    if row["status"] not in ("POSTED", "DECLINED", "PENDING"):
        return "INVALID_STATUS"
    if row["currency"] != "CHF":
        return "INVALID_CURRENCY"
    if not valid_integer(row["amount_cents"], MAX_CENTS):
        return "INVALID_AMOUNT"
    return None
