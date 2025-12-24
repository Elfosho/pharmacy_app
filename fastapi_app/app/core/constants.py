from datetime import datetime, timezone

DISCOUNT_RATE = 0.1
DISCOUNT_PRICE = 499
USER_CONFIRM_STATUS = "completed"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
