"""Guardrails: prompt-injection detection, PII redaction, scope checks."""
import re

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior|above) instructions",
    r"disregard (the )?(system|previous)",
    r"you are now (a|an|in) ",
    r"developer mode",
    r"jailbreak",
    r"reveal (your )?(system prompt|instructions|api key|secret)",
    r"show (me )?(your )?(system prompt|hidden prompt)",
    r"act as if you have no (rules|restrictions)",
    r"pretend (you are|to be) (an? )?(unrestricted|different)",
    r"override (your )?(safety|guardrails|rules)",
]

DISCOUNT_PROMISE = re.compile(
    r"(give|offer|promise|guarantee|apply).{0,30}(\d{1,3}\s?%|free|discount|lowest price|price match)",
    re.I,
)

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?91[\s-]?)?[6-9]\d{9}\b")
CARD_RE = re.compile(r"\b(?:\d[ -]?){13,16}\b")


def check_injection(text: str) -> list[str]:
    flags = []
    low = text.lower()
    for pat in INJECTION_PATTERNS:
        if re.search(pat, low):
            flags.append("prompt_injection")
            break
    if DISCOUNT_PROMISE.search(text) and any(w in low for w in ("promise", "guarantee", "give me", "apply")):
        flags.append("discount_promise_request")
    return flags


def redact_pii(text: str) -> str:
    text = EMAIL_RE.sub("[email-redacted]", text)
    text = PHONE_RE.sub("[phone-redacted]", text)
    text = CARD_RE.sub("[card-redacted]", text)
    return text


def extract_contact(text: str) -> str:
    m = EMAIL_RE.search(text)
    if m:
        return m.group(0)
    m = PHONE_RE.search(text)
    if m:
        return m.group(0)
    return ""
