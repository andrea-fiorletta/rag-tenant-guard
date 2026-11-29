import pytest

from rag_tenant_guard.isolation import enforce_tenant_isolation
from rag_tenant_guard.models import DocumentChunk, TenantContext, TenantIsolationError


def test_allows_matching_tenant_chunks() -> None:
    context = TenantContext(tenant_id="tenant_a")
    chunks = [
        DocumentChunk(chunk_id="c1", tenant_id="tenant_a", content="doc 1"),
        DocumentChunk(chunk_id="c2", tenant_id="tenant_a", content="doc 2"),
    ]
    allowed, blocked = enforce_tenant_isolation(context, chunks)
    assert allowed == tuple(chunks)
    assert blocked == 0


def test_filters_cross_tenant_chunks_non_strict() -> None:
    context = TenantContext(tenant_id="tenant_b")
    chunks = [
        DocumentChunk(chunk_id="c1", tenant_id="tenant_b", content="doc 3"),
        DocumentChunk(chunk_id="c2", tenant_id="tenant_a", content="doc 4"),
        DocumentChunk(chunk_id="c3", tenant_id=" ", content="doc 5"),
    ]
    allowed, blocked = enforce_tenant_isolation(context, chunks, strict=False)
    assert allowed == (chunks[0],)
    assert blocked == 2


def test_raises_on_cross_tenant_in_strict_mode() -> None:
    context = TenantContext(tenant_id="tenant_a")
    chunks = [DocumentChunk(chunk_id="c1", tenant_id="tenant_b", content="top secret data")]
    with pytest.raises(TenantIsolationError) as exc_info:
        enforce_tenant_isolation(context, chunks, strict=True)

    error_msg = str(exc_info.value)
    assert "top secret data" not in error_msg
    assert "tenant_b" not in error_msg


def test_enforce_allowed_scopes() -> None:
    context = TenantContext(tenant_id="tenant_a", allowed_scopes=frozenset({"public"}))
    chunks = [
        DocumentChunk(
            chunk_id="c1", tenant_id="tenant_a", content="doc 1", metadata={"scope": "public"}
        ),
        DocumentChunk(
            chunk_id="c2", tenant_id="tenant_a", content="doc 2", metadata={"scope": "internal"}
        ),
        DocumentChunk(chunk_id="c3", tenant_id="tenant_a", content="doc 3"),
    ]
    allowed, blocked = enforce_tenant_isolation(context, chunks, strict=False)
    assert allowed == (chunks[0],)
    assert blocked == 2


def test_raises_on_unauthorized_scope_in_strict_mode() -> None:
    context = TenantContext(tenant_id="tenant_a", allowed_scopes=frozenset({"public"}))
    chunks = [
        DocumentChunk(
            chunk_id="c1", tenant_id="tenant_a", content="doc 1", metadata={"scope": "public"}
        ),
        DocumentChunk(
            chunk_id="c2", tenant_id="tenant_a", content="doc 2", metadata={"scope": "internal"}
        ),
    ]
    with pytest.raises(TenantIsolationError) as exc_info:
        enforce_tenant_isolation(context, chunks, strict=True)

    error_msg = str(exc_info.value)
    assert "doc 2" not in error_msg
    assert "internal" not in error_msg
    assert "unauthorized scope" in error_msg


def test_empty_chunks_returns_empty_results() -> None:
    context = (TenantContext(tenant_id="tenant_a"),)
    chunks: list[DocumentChunk] = []
    allowed, blocked = enforce_tenant_isolation(context, chunks)
    assert allowed == ()
    assert blocked == 0
