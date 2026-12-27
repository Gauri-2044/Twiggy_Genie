import re

_SECRET_PATTERNS = (
    re.compile(r"\bBearer\s+[A-Za-z0-9._~-]+", re.I),
    re.compile(r"\beval_[A-Za-z0-9_-]{20,}\b"),
)


def sanitize_text(value: str) -> str:
    for pattern in _SECRET_PATTERNS:
        value = pattern.sub("[redacted]", value)
    return value[:8000]


def guard_order_claims(value: str, *, order_verified: bool) -> str:
    order_claim = re.compile(
        r"\b(?:order\s+(?:was|has been|is)\s+(?:placed|accepted|preparing|delivered|cancelled)|"
        r"successfully\s+placed\s+(?:your\s+)?order)\b",
        re.I,
    )
    if not order_verified and order_claim.search(value):
        return "I haven't verified or placed an order in this turn. Ask me to track an order, or request a cart preview before ordering."
    return sanitize_text(value)


def sanitize_tool_data(value):
    """Keep structured commerce facts while dropping free-form restaurant text."""
    if isinstance(value, list):
        return [sanitize_tool_data(item) for item in value[:100]]
    if isinstance(value, dict):
        return {
            key: sanitize_tool_data(item)
            for key, item in value.items()
            if key not in {"description", "confirmation_id", "token", "access_token"}
        }
    if isinstance(value, str):
        return sanitize_text(value)
    return value
