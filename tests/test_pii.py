from rag_tenant_guard.pii import redact_pii


def test_redacts_email() -> None:
    text = "Contact alice@example.com for details."
    redacted, matches = redact_pii(text)

    assert redacted == "Contact [REDACTED_EMAIL] for details."
    assert len(matches) == 1
    assert matches[0].kind == "EMAIL"


def test_redacts_api_key_and_credit_card() -> None:
    text = "Key sk-AbCdEfGhIjKlMnOpQrSt12 and card 4532-1234-5678-9010."
    redacted, matches = redact_pii(text)

    assert redacted == "Key [REDACTED_API_KEY] and card [REDACTED_CREDIT_CARD]."
    assert len(matches) == 2
    assert [m.kind for m in matches] == ["API_KEY", "CREDIT_CARD"]


def test_handles_overlapping_matches_cleanly() -> None:
    text = "sk-12345678901234567890"
    redacted, matches = redact_pii(text)

    assert redacted == "[REDACTED_API_KEY]"
    assert len(matches) == 1
    assert matches[0].kind == "API_KEY"


def test_text_without_pii_remains_unchanged() -> None:
    text = "Just a regular internal note with order #42."
    redacted, matches = redact_pii(text)

    assert redacted == text
    assert matches == ()


def test_empty_text_returns_empty_result() -> None:
    redacted, matches = redact_pii("")

    assert redacted == ""
    assert matches == ()
