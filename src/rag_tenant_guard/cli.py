from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from rag_tenant_guard.guard import guard_chunks
from rag_tenant_guard.models import DocumentChunk, GuardError, TenantContext


def _parse_chunks(raw: object) -> list[DocumentChunk]:
    if not isinstance(raw, list):
        msg = "Input JSON must be a list of chunk objects."
        raise ValueError(msg)

    chunks: list[DocumentChunk] = []
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            msg = f"Item at index {index} must be a JSON object."
            raise ValueError(msg)

        chunk_id = item.get("chunk_id")
        tenant_id = item.get("tenant_id")
        content = item.get("content")
        metadata = item.get("metadata", {})
        score = item.get("score", 0.0)

        if (
            not isinstance(chunk_id, str)
            or not isinstance(tenant_id, str)
            or not isinstance(content, str)
        ):
            msg = f"Item at index {index} requires string fields: chunk_id, tenant_id, content."
            raise ValueError(msg)

        if not isinstance(metadata, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in metadata.items()
        ):
            msg = f"Item at index {index} has invalid metadata (expected dict[str, str])."
            raise ValueError(msg)

        if not isinstance(score, (int, float)) or isinstance(score, bool):
            msg = f"Item at index {index} has invalid score (expected float)."
            raise ValueError(msg)

        chunks.append(
            DocumentChunk(
                chunk_id=chunk_id,
                tenant_id=tenant_id,
                content=content,
                metadata=metadata,
                score=float(score),
            )
        )

    return chunks


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rag-tenant-guard",
        description="Inspect and sanitize RAG document chunks for a target tenant.",
    )
    parser.add_argument(
        "input_file",
        nargs="?",
        help="Path to a JSON file containing a list of chunks (defaults to stdin).",
    )
    parser.add_argument(
        "--tenant",
        required=True,
        help="Target tenant_id allowed to access the chunks.",
    )
    parser.add_argument(
        "--scope",
        action="append",
        default=[],
        help="Allowed scope (repeatable, e.g. --scope public --scope internal).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail immediately on the first tenant or scope violation.",
    )
    parser.add_argument(
        "--no-redact",
        action="store_true",
        help="Disable PII redaction on authorized chunks.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        raw_text = (
            Path(args.input_file).read_text(encoding="utf-8")
            if args.input_file
            else sys.stdin.read()
        )
        chunks = _parse_chunks(json.loads(raw_text))
        context = TenantContext(
            tenant_id=args.tenant,
            allowed_scopes=frozenset(args.scope),
        )
        result = guard_chunks(
            context,
            chunks,
            strict=args.strict,
            redact=not args.no_redact,
        )
    except (OSError, ValueError, GuardError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(asdict(result), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
