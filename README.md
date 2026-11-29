# rag-tenant-guard

<div align="center">

**Un confine deterministico per pipeline RAG multi-tenant.**

Filtra i chunk per tenant e scope e, per impostazione predefinita, maschera alcuni
pattern di dati sensibili prima che i contenuti raggiungano il prompt dell'LLM.

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Zero dependencies](https://img.shields.io/badge/dependencies-0-6E40C9?style=for-the-badge)](pyproject.toml)
[![Mypy strict](https://img.shields.io/badge/mypy-strict-00A3E0?style=for-the-badge)](pyproject.toml)
[![CI](https://github.com/andrea-fiorletta/rag-tenant-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/andrea-fiorletta/rag-tenant-guard/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-22C55E?style=for-the-badge)](LICENSE)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=700&size=22&duration=3000&pause=700&color=64FFDA&center=true&vCenter=true&width=760&lines=Tenant+mismatch%3F+Reject.;Scope+validato+prima+del+prompt.;PII+redacted+before+the+LLM.;RAG+multi-tenant%2C+by+design.">
  <img alt="rag-tenant-guard: tenant and scope filtering with PII redaction" src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=700&size=22&duration=3000&pause=700&color=0F766E&center=true&vCenter=true&width=760&lines=Tenant+mismatch%3F+Reject.;Scope+validato+prima+del+prompt.;PII+redacted+before+the+LLM.;RAG+multi-tenant%2C+by+design.">
</picture>

</div>

---

## Perché usarlo

In una pipeline RAG multi-tenant, i risultati del retriever vanno verificati prima
di inserirli nel contesto dell'LLM. `rag-tenant-guard` controlla ogni chunk,
esclude quelli che non appartengono al tenant o allo scope autorizzato e redige
alcuni pattern sensibili dai chunk ammessi.

```mermaid
flowchart LR
    A([Vector store]) -->|chunk recuperati| B{Tenant corretto?}
    B -->|No| X[Escluso]
    B -->|Sì| C{Scope autorizzato?}
    C -->|No| X
    C -->|Sì| P[Redazione PII]
    P --> D([GuardResult])
    D --> E([Prompt LLM])
    X -.->|blocked_count| R[Audit applicativo]
    P -.->|redactions_count| R
```

Il pacchetto è un controllo nel flusso applicativo: va applicato ai risultati del
retriever prima di costruire il prompt. Non sostituisce autorizzazione, sicurezza
del vector store, controlli sugli altri dati inviati al modello o verifiche
operative della pipeline.

## Funzionalità

| Controllo | Comportamento |
|---|---|
| Isolamento tenant | Il `tenant_id` di ogni chunk deve corrispondere a quello del `TenantContext`. |
| Validazione tenant | Il tenant del contesto non può essere vuoto o avere spazi iniziali/finali. |
| Scope | Se `allowed_scopes` non è vuoto, `metadata["scope"]` deve essere presente e autorizzato. |
| Modalità filter | Esclude i chunk non validi e li conta in `blocked_count`. |
| Modalità strict | Solleva `TenantIsolationError` al primo chunk non valido. |
| Redazione PII | Sostituisce email, alcuni formati di API key e sequenze simili a carte di credito. |
| Dipendenze runtime | Nessuna dipendenza esterna. |

La redazione è basata su pattern, non è un rilevatore completo di dati sensibili:
può non riconoscere formati diversi e non verifica che un numero individuato sia
una carta valida. `redactions_count` conta le occorrenze redatte nei soli chunk
autorizzati.

## Installazione

Il pacchetto richiede Python 3.12 o successivo. Clona il repository e installalo
in modalità editable:

```bash
git clone https://github.com/andrea-fiorletta/rag-tenant-guard.git
cd rag-tenant-guard
python -m venv .venv
```

Attiva l'ambiente virtuale:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Poi installa il progetto:

```bash
python -m pip install -e .
```

## Esempio rapido

`guard_chunks` verifica tenant e scope prima di redigere i chunk autorizzati.
L'oggetto restituito contiene i chunk ammessi e i conteggi delle decisioni:

```python
from rag_tenant_guard import DocumentChunk, TenantContext, guard_chunks

context = TenantContext(
    tenant_id="tenant-acme",
    allowed_scopes=frozenset({"public", "internal"}),
)

chunks = (
    DocumentChunk(
        chunk_id="chunk-01",
        tenant_id="tenant-acme",
        content="Contatta alice@acme.com per il rollout.",
        metadata={"scope": "internal"},
        score=0.94,
    ),
    DocumentChunk(
        chunk_id="chunk-02",
        tenant_id="tenant-other",
        content="Dati riservati di un altro tenant.",
        metadata={"scope": "internal"},
        score=0.91,
    ),
)

result = guard_chunks(context, chunks)

assert len(result.allowed_chunks) == 1
assert result.blocked_count == 1
assert result.redactions_count == 1
assert result.allowed_chunks[0].content == (
    "Contatta [REDACTED_EMAIL] per il rollout."
)
```

Usa `result.allowed_chunks` per costruire il contesto da inviare all'LLM. I chunk
originali non vengono modificati.

## Modalità di utilizzo

Per impostazione predefinita, `guard_chunks` filtra i chunk e redige le PII:

```python
result = guard_chunks(context, chunks)
```

Puoi disattivare la redazione oppure interrompere l'elaborazione al primo
chunk non autorizzato:

```python
result = guard_chunks(context, chunks, redact=False)
result = guard_chunks(context, chunks, strict=True)
```

In modalità strict viene sollevata `TenantIsolationError`. Il messaggio indica
l'ID del chunk e il motivo del rifiuto, senza includere il contenuto né l'ID del
tenant estraneo.

Se `allowed_scopes` è vuoto, il controllo scope è disabilitato. Per applicare
una policy di scope, passa l'insieme degli scope consentiti:

```python
context = TenantContext(
    tenant_id="tenant-acme",
    allowed_scopes=frozenset({"public"}),
)
```

## API e modelli

Le API principali sono disponibili dal package:

```python
from rag_tenant_guard import (
    DocumentChunk,
    GuardResult,
    RedactionMatch,
    TenantContext,
    TenantIsolationError,
    enforce_tenant_isolation,
    guard_chunks,
    redact_pii,
)
```

- `TenantContext`: tenant corrente e scope consentiti.
- `DocumentChunk`: testo, tenant, metadati e score del chunk.
- `GuardResult`: tenant, chunk ammessi, numero di chunk bloccati e occorrenze redatte.
- `RedactionMatch`: intervallo e tipo di una corrispondenza trovata.
- `enforce_tenant_isolation`: applica i controlli tenant/scope senza redazione e
  restituisce `(chunk_ammessi, numero_bloccati)`.
- `redact_pii`: restituisce il testo redatto e le corrispondenze individuate.

`TenantContext` è immutabile e usa un `frozenset` per gli scope. I modelli
`DocumentChunk` e `GuardResult` sono dataclass `frozen` con `slots`.

## Sviluppo e test

Il progetto usa Ruff, Mypy in modalità strict e pytest:

```bash
ruff format --check src tests
ruff check src tests
mypy src tests
pytest
```

## Roadmap

- [x] Dataclass e gerarchia delle eccezioni
- [x] Validazione tenant e scope
- [x] Modalità filter e strict
- [x] Redazione PII deterministica con gestione delle corrispondenze sovrapposte
- [x] Pipeline end-to-end con `guard_chunks` e `GuardResult`
- [x] CLI per ispezione locale
- [x] CI su GitHub Actions

## Licenza

Distribuito con licenza [MIT](LICENSE).
