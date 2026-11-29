"""Zero-dependency multi-tenant isolation and PII redaction for RAG pipelines."""

from rag_tenant_guard.guard import guard_chunks
from rag_tenant_guard.isolation import enforce_tenant_isolation
from rag_tenant_guard.models import (
    DocumentChunk,
    GuardResult,
    RedactionMatch,
    TenantContext,
    TenantIsolationError,
)
from rag_tenant_guard.pii import redact_pii

__all__ = [
    "DocumentChunk",
    "GuardResult",
    "RedactionMatch",
    "TenantContext",
    "TenantIsolationError",
    "enforce_tenant_isolation",
    "guard_chunks",
    "redact_pii",
]
