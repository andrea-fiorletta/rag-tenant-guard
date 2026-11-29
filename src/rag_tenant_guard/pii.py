import re

from rag_tenant_guard.models import RedactionMatch

_PII_PATTERNS = {
    "EMAIL": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "API_KEY": re.compile(r"\b(?:sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"),
    "CREDIT_CARD": re.compile(r"\b(?:\d[ -]*?){13,19}\b"),
}


def redact_pii(text: str) -> tuple[str, tuple[RedactionMatch, ...]]:
    """Detect and mask sensitive PII entities in text."""
    if not text:
        return ("", ())
    matches: list[RedactionMatch] = []
    for kind, pattern in _PII_PATTERNS.items():
        for m in pattern.finditer(text):
            matches.append(RedactionMatch(start=m.start(), end=m.end(), kind=kind))
    matches.sort(key=lambda m: (m.start, -(m.end - m.start)))
    redacted = text
    non_overlapping: list[RedactionMatch] = []
    last_end = -1
    for match in matches:
        if match.start >= last_end:
            non_overlapping.append(match)
            last_end = match.end
    for match in reversed(non_overlapping):
        redacted = f"{redacted[: match.start]}[REDACTED_{match.kind}]{redacted[match.end :]}"
    return redacted, tuple(non_overlapping)
