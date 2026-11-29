from collections.abc import Iterable
from dataclasses import replace

from rag_tenant_guard.isolation import enforce_tenant_isolation
from rag_tenant_guard.models import DocumentChunk, GuardResult, TenantContext
from rag_tenant_guard.pii import redact_pii


def guard_chunks(
    context: TenantContext,
    chunks: Iterable[DocumentChunk],
    *,
    strict: bool = False,
    redact: bool = True,
) -> GuardResult:
    """Enforce tenant isolation first, then redact PII from authorized chunks."""
    authorized_chunks, blocked_count = enforce_tenant_isolation(context, chunks, strict=strict)

    if not redact:
        return GuardResult(
            tenant_id=context.tenant_id,
            allowed_chunks=authorized_chunks,
            blocked_count=blocked_count,
            redactions_count=0,
        )

    sanitized_chunks: list[DocumentChunk] = []
    redactions_count = 0

    for chunk in authorized_chunks:
        redacted_text, matches = redact_pii(chunk.content)

        if matches:
            sanitized_chunks.append(replace(chunk, content=redacted_text))
            redactions_count += len(matches)
        else:
            sanitized_chunks.append(chunk)

    return GuardResult(
        tenant_id=context.tenant_id,
        allowed_chunks=tuple(sanitized_chunks),
        blocked_count=blocked_count,
        redactions_count=redactions_count,
    )
