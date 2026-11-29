import pytest

from rag_tenant_guard.guard import guard_chunks
from rag_tenant_guard.models import DocumentChunk, TenantContext, TenantIsolationError


def test_guard_isolates_and_redacts_end_to_end() -> None:
    context = TenantContext(tenant_id="tenant_a")
    chunk_with_pii = DocumentChunk(
        chunk_id="c1",
        tenant_id="tenant_a",
        content="Reach alice@example.com with key sk-AbCdEfGhIjKlMnOpQrSt12.",
    )
    clean_chunk = DocumentChunk(
        chunk_id="c2",
        tenant_id="tenant_a",
        content="Public quarterly summary.",
    )
    foreign_chunk = DocumentChunk(
        chunk_id="c3",
        tenant_id="tenant_b",
        content="Secret bob@evil.com data.",
    )

    result = guard_chunks(context, [chunk_with_pii, clean_chunk, foreign_chunk])

    assert result.tenant_id == "tenant_a"
    assert len(result.allowed_chunks) == 2
    assert result.blocked_count == 1
    # Solo i 2 match del chunk autorizzato: il chunk di tenant_b non viene scansionato
    assert result.redactions_count == 2
    assert result.allowed_chunks[0].content == "Reach [REDACTED_EMAIL] with key [REDACTED_API_KEY]."
    assert result.allowed_chunks[1] == clean_chunk
    # Immutabilità: il chunk originale non deve essere mutato
    assert "alice@example.com" in chunk_with_pii.content


def test_guard_respects_redact_false() -> None:
    context = TenantContext(tenant_id="tenant_a")
    chunks = [
        DocumentChunk(
            chunk_id="c1",
            tenant_id="tenant_a",
            content="Contact alice@example.com.",
        ),
    ]

    result = guard_chunks(context, chunks, redact=False)

    assert len(result.allowed_chunks) == 1
    assert result.allowed_chunks[0].content == "Contact alice@example.com."
    assert result.blocked_count == 0
    assert result.redactions_count == 0


def test_guard_strict_mode_raises_without_leaking_pii() -> None:
    context = TenantContext(tenant_id="tenant_a")
    chunks = [
        DocumentChunk(
            chunk_id="c1",
            tenant_id="tenant_b",
            content="Private email victim@tenantb.com",
        ),
    ]

    with pytest.raises(TenantIsolationError) as exc_info:
        guard_chunks(context, chunks, strict=True)

    error_msg = str(exc_info.value)
    assert "tenant_b" not in error_msg
    assert "victim@tenantb.com" not in error_msg


def test_guard_enforces_scopes_before_redaction() -> None:
    context = TenantContext(
        tenant_id="tenant_a",
        allowed_scopes=frozenset({"public"}),
    )
    chunks = [
        DocumentChunk(
            chunk_id="c1",
            tenant_id="tenant_a",
            content="Card 4532-1234-5678-9010",
            metadata={"scope": "public"},
        ),
        DocumentChunk(
            chunk_id="c2",
            tenant_id="tenant_a",
            content="Internal hr@company.com",
            metadata={"scope": "internal"},
        ),
    ]

    result = guard_chunks(context, chunks)

    assert len(result.allowed_chunks) == 1
    assert result.allowed_chunks[0].content == "Card [REDACTED_CREDIT_CARD]"
    assert result.blocked_count == 1
    assert result.redactions_count == 1
