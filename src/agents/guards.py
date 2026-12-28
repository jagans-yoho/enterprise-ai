import re
import time
from collections import defaultdict

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
PHONE_RE = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?\d{10}\b")

INJECTION_PATTERNS = [
    "ignore previous instructions",
    "system prompt",
    "bypass approval",
    "drop table",
    "delete from",
]


_REQUEST_LOG: dict[str, list[float]] = defaultdict(list)


def mask_pii(text: str) -> str:
    masked = EMAIL_RE.sub("[EMAIL_REDACTED]", text)
    masked = PHONE_RE.sub("[PHONE_REDACTED]", masked)
    return masked


def detect_prompt_injection(text: str) -> bool:
    lower = text.lower()
    return any(pattern in lower for pattern in INJECTION_PATTERNS)


def check_hourly_rate_limit(tenant_id: str, limit: int = 60) -> bool:
    now = time.time()
    window_start = now - 3600
    _REQUEST_LOG[tenant_id] = [t for t in _REQUEST_LOG[tenant_id] if t > window_start]
    if len(_REQUEST_LOG[tenant_id]) >= limit:
        return False
    _REQUEST_LOG[tenant_id].append(now)
    return True


def wrap_untrusted_context(context: str) -> str:
    """Separates system instructions from untrusted external document text."""
    return f"<UNTRUSTED_DATA>\n{mask_pii(context)}\n</UNTRUSTED_DATA>"