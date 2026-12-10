# Prumo — Architecture

> Status: **living document**. Items marked _(to verify)_ are assumptions we still have to confirm against the real tool or data source. Numbers about data volume are measured in Phase 1, not guessed here.

## 1. What the system does

Prumo helps construction companies decide **whether to bid on a public-works tender and at what price**. It turns scattered public data into four answers:

| Question the contractor asks | Product feature | Main data |
|---|---|---|
| "Is this tender worth my time?" | **Tender score** (0–100) with estimated value and deadline on the card | PNCP tenders + items |
| "Is the price too low?" | **Margin vs SINAPI** (tender's budget sheet vs official reference costs) | Tender PDFs/spreadsheets + SINAPI |
| "Does this buyer pay on time?" | **Buyer indicators** (days to pay, amendments, cancellations) — facts with source, not a grade; the user sets their own tolerance as a filter | TCE-PE, TCE-PB payment data + PNCP contracts |
| "Who wins this kind of work, and what do I need to compete?" | **Competitor rating** and **"plan a new type of work"** (requirements gap, consortium partners) | PNCP results + tender PDFs (requirements, disqualification reasons) + CNPJ |
| "~100 tenders come out per day — which ones should I even open?" | **Tender sheet** (one fixed, short set of fields per tender) + **daily digest** ranked by score | PNCP + AI extraction |

### Tender sheet (user-validated field list)
Users complained that existing tools show *too much* text. The sheet is a fixed, scannable set of fields — same order for every tender:

| Field | Source |
|---|---|
| Estimated value, proposal deadline, buyer, city/UF | PNCP API (structured) |
| Bidding portal where the session happens (Licitanet, BNC, Compras.gov, …) + link | PNCP API: `usuarioNome`, `linkSistemaOrigem` (structured) |
| Modality and dispute mode (open, open-closed, …) | PNCP API: `modalidadeNome`, `modoDisputaNome` (structured) |
| Award criterion (lowest price, highest discount, …) | PNCP items API: `criterioJulgamentoNome` (structured) |
| Execution regime (global lump-sum, unit price, integrated contracting, …) | Tender PDF → AI |
| Technical qualification: the "relevant portions" and minimum quantities required | Tender PDF → AI |
| Technical record (CAT/acervo) required for the professional | Tender PDF → AI |
| Consortium allowed? | Tender PDF → AI |
| Bid guarantee required? (% / amount) | Tender PDF → AI |
| Required documents beyond the standard set (only the unusual ones) | Tender PDF → AI |

Rule: **use structured API fields whenever they exist; call the LLM only for what lives inside documents.** Cheaper, faster and more reliable.

### Buyer indicators (facts, not grades)
"Bad payer" is a judgment, and what is acceptable varies by company (a 30-day job paid in 60 days may be normal for one contractor and unacceptable for another). So Prumo **shows measured facts with their source and lets each user decide**:

| Layer | What it is | When |
|---|---|---|
| **1. Public facts** | Median days from approved measurement to payment (TCE-PE chronological payment order, TCE-PB SAGRES); share of contracts with time/value amendments, rescinded contracts, cancelled or deserted tenders (PNCP _(to verify amendments in contracts API)_). Shown as e.g. "median 47 days to pay — TCE-PE, 2025, 120 payments". When there is no data the UI says so ("no payment data for AL"). | MVP (Phase 4) |
| **2. User tolerance as a filter** | Each user sets their own threshold (e.g. "only buyers that pay within 60 days") and it becomes a filter and a score input. | With the web app (Phase 5) |
| **3. Private notes** | A company can tag a buyer ("pays well", "delays") with a comment, visible only to that company. Value from the first user, no exposure, no cold start. | After MVP |
| **4. Anonymous collective signal** | Only aggregated and only above a minimum number of companies (e.g. "5 companies flagged delays"). | v2, if there are enough users |

Public user reviews were rejected: empty at launch, contractors will not openly criticize the buyers they bid for, and public anonymous reviews carry defamation risk.

Scope for the MVP: **ingest Brazil-wide from PNCP, focus analysis and UI on the Northeast**, buyer payment indicators for **PE and PB** first (best state audit-court data).

## 2. End-to-end view

```mermaid
flowchart LR
    subgraph Sources["Public sources"]
        PNCP["PNCP API<br/>tenders, items, results, documents"]
        PDF["Tender PDFs / budget sheets<br/>(PNCP documents endpoint)"]
        SINAPI["SINAPI<br/>monthly reference costs (Caixa/IBGE)"]
        CNPJ["Receita Federal CNPJ<br/>open data dump"]
        TCE["TCE-PE / TCE-PB<br/>municipal payments"]
    end

    subgraph DBX["Databricks Free Edition (Unity Catalog)"]
        LAND["Landing<br/>UC Volume: raw files"]
        BRZ["Bronze<br/>Delta: raw JSON + metadata"]
        SLV["Silver<br/>Delta: clean, typed, deduplicated"]
        AI["AI extraction<br/>Claude API on PDFs"]
        GLD["Gold<br/>dbt models: facts, dims, ratings, scores"]
    end

    SERVE["Serving DB<br/>Postgres (free tier)"]
    API["Read API<br/>FastAPI"]
    WEB["Web app<br/>(evolves from mockup/)"]

    PNCP --> LAND
    PDF --> LAND
    SINAPI --> LAND
    CNPJ --> LAND
    TCE --> LAND
    LAND --> BRZ --> SLV --> GLD
    SLV --> AI --> SLV
    GLD -->|daily export| SERVE --> API --> WEB

    GH["GitHub Actions<br/>lint, tests, dbt build, deploy"] -.-> DBX
    GH -.-> API
```

## 3. Data sources

| Source | Access | What we take | Refresh | Notes |
|---|---|---|---|---|
| **PNCP – Consultas API** | `https://pncp.gov.br/api/consulta` (public, no auth). Swagger: `/swagger-ui/index.html` | Tenders (`/v1/contratacoes/publicacao`), item results with winner CNPJ and awarded value, contracts, amendments | Daily, incremental | Paginated (`totalPaginas`, `paginasRestantes`). No bulk download; data for one tender is spread across several endpoints. Small municipalities (≤ 20k inhabitants) have until ~2027 to publish here, so coverage is partial today. |
| **PNCP – documents** | `/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}/arquivos` | Tender notice (edital), budget sheet, judgment minutes (atas) | On new/updated tender | Unstructured PDFs/XLSX → AI extraction. Files may come as **ZIP archives** (observed: edital delivered as `.zip`) → unzip step in landing. Item-level fields (e.g. award criterion) come from `/api/pncp/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}/itens`. |
| **SINAPI** | Monthly files published by Caixa/IBGE _(to verify exact download format)_ | Input prices and compositions by state, with/without payroll tax relief | Monthly | Reference for "margin vs SINAPI". |
| **CNPJ (Receita Federal)** | Open-data dump _(to verify current URL)_ | Company registry: age, size, capital, partners, CNAE, status | Monthly | Large: the main reason Spark is needed for joins. |
| **TCE-PE** | Open data / Tome Conta API _(to verify endpoints)_ | Chronological payment order of municipalities | Monthly | Feeds the buyer payment rating. |
| **TCE-PB** | SAGRES open data portal _(to verify endpoints)_ | Commitments (empenhos) and payments | Monthly | Recent months can be incomplete. |

**Legal/ethical rules:** only public APIs and open data; no scraping of sites whose terms forbid it. Ratings are presented as **indicators computed from public data, with the source shown**, never as accusations. Personal data (individuals' CPF, partners' names) is minimized and not exposed in the UI (LGPD).

## 4. Layers (medallion)

All tables live in Unity Catalog: `prumo.<layer>.<table>`.

### Landing — UC Volume `prumo.landing.raw`
- Files exactly as received: JSON pages, PDFs, ZIP/CSV dumps.
- Path convention: `/{source}/{entity}/ingestion_date=YYYY-MM-DD/{run_id}/...`
- Purpose: **replayability**. If a transformation bug appears, we reprocess from landing without calling the API again.

### Bronze — Delta, append-only
- One row per raw record, payload kept as-is (JSON string/struct).
- Metadata columns on every table: `_ingested_at`, `_run_id`, `_source_url`, `_source_file`.
- Written by **PySpark** jobs. Schema-on-read; no business logic.

### Silver — Delta, cleaned and conformed
- Typed columns, normalized names, deduplicated by business key (e.g. `numeroControlePNCP`), written with **`MERGE`** so re-runs are idempotent.
- Main tables:

| Table | Grain | Key |
|---|---|---|
| `contratacoes` | one tender | `numero_controle_pncp` |
| `itens` | one tender item | tender key + `numero_item` |
| `resultados_item` | one bidder result per item | item key + supplier CNPJ |
| `contratos` / `termos_aditivos` | one contract / amendment | PNCP contract key |
| `documentos` | one file of a tender | tender key + `sequencial_documento` |
| `orgaos` | one public buyer | CNPJ |
| `empresas` | one company (from CNPJ dump) | CNPJ |
| `sinapi_insumos`, `sinapi_composicoes` | item × state × month | code + UF + reference month |
| `tce_pagamentos` | one payment | source-specific key |
| `edital_extracao` | AI-extracted facts per tender | tender key + `doc_hash` + `prompt_version` |

- **Data quality checks** at silver: not-null keys, uniqueness, valid ranges (value > 0, dates consistent). Failing rows go to a `_quarantine` table instead of breaking the pipeline.
  - Quarantine is for *invalid* data only. Valid-but-unexpected data gets a **flag** instead. Observed in real data: a tender registered on PNCP in Dec/2026 whose proposal window was May–Jun/2026 (Boca da Mata/AL) — consistent dates, just published late. It gets `publicado_apos_encerramento = true` (`dataEncerramentoProposta < dataPublicacaoPncp`): excluded from open tenders, kept for history (its results still feed competitor ratings).

### AI extraction (Claude) — silver enrichment
Claude is used where fixed rules cannot work:

| Task | Input | Output (strict JSON schema) |
|---|---|---|
| Classify type of work | `objetoCompra` text | `tipologia` (hospital/UBS, paving, school, square, …) + confidence |
| Extract tender sheet fields | Tender PDF | execution regime, technical qualification (relevant portions + minimum quantities), required technical record, consortium allowed, bid guarantee, unusual required documents, minimum capital |
| Extract budget sheet | Budget PDF/XLSX | items with unit, quantity, unit price |
| Match items to SINAPI | Extracted item description | SINAPI code candidates (retrieval first, LLM to pick/justify) |
| Disqualification reasons | Judgment minutes (atas) | company CNPJ + reason category |

Design rules:
- **Cache by `doc_hash` + `prompt_version`**: a document is never sent twice for the same prompt → controls cost.
- Smaller/cheaper model for classification, stronger model for long-PDF extraction; model IDs live in config, not in code.
- Outputs validated against a schema; invalid responses retried once, then quarantined.
- A small hand-labeled sample is kept as an **evaluation set** to measure extraction accuracy when prompts change.

### Gold — dbt (`dbt-databricks`)
Business models, tested and documented with dbt.

| Model | Purpose |
|---|---|
| `dim_orgao`, `dim_empresa`, `dim_tipologia`, `dim_tempo` | Dimensions |
| `fct_licitacao` | One row per tender with estimated value, deadline, tipologia, region |
| `fct_resultado` | Winners, awarded value, discount vs estimate, number of bidders, disqualified count |
| `mart_rating_orgao` | Buyer indicators: median/p90 days to pay, number of payments observed, % contracts with amendments, % rescinded, % tenders cancelled; data coverage flag |
| `mart_rating_empresa` | Competitor rating: win rate and avg discount by tipologia/region, active contracts |
| `mart_margem_sinapi` | Tender budget vs SINAPI by item and total |
| `mart_requisitos_tipologia` | Typical requirements per tipologia/region ("what do I need to have") |
| `mart_score_licitacao` | Final 0–100 score combining margin, buyer rating, expected competition, fit |

- dbt tests: `unique`, `not_null`, `relationships`, accepted values, plus custom tests (e.g. discount between −10% and 60%).
- `dbt docs` published as part of the portfolio.
- **Backtest** of the score: using past tenders, check whether the predicted winning-discount range contained the real one.

### Serving
- Gold marts exported daily to **Postgres** (free tier, e.g. Supabase or Neon _(to choose)_). Reason: Databricks Free Edition is not meant to serve a public web app 24/7, and a small Postgres is cheap and fast for reads.
- **Read API — FastAPI.** The browser cannot talk to Postgres directly, so a thin read-only API sits in between:
  - Endpoints such as `GET /licitacoes` (filters: UF, tipologia, value range, max days to pay, deadline), `GET /licitacoes/{id}`, `GET /orgaos/{cnpj}`, `GET /tipologias/{id}/plano`.
  - Pydantic response models (typed, self-documented contract; automatic OpenAPI docs at `/docs`).
  - Read-only database user; queries only gold views exported to Postgres.
  - Tested with pytest + FastAPI `TestClient`; deployed as a small container on a free tier _(host to choose)_.
- **Web app**: evolves from `mockup/index.html` (same screens: open tenders with filters, tender detail, plan a new type of work). Kept deliberately simple — the portfolio value is in the data platform.

## 5. Orchestration

- **Databricks Jobs** (Workflows) run the pipeline daily:
  `ingest_pncp → bronze_to_silver → ai_extraction → dbt_build → export_to_postgres`
- Monthly jobs for SINAPI, CNPJ and TCE sources.
- **Daily digest**: after the daily run, each user gets the new tenders matching their filters (region, tipologia, minimum value), ranked by score, as a short list of tender sheets (email first; WhatsApp later).
- Ingestion is **incremental**: a watermark (last `dataAtualizacaoGlobal` processed) is stored in a control table; each run asks only for what changed, with a small overlap window to catch late updates.
- Retries with exponential backoff on 5xx/timeouts; polite rate limiting on public APIs.
- Databricks Free Edition quotas/limits _(to verify)_ may shape job size and schedule.

## 6. CI/CD (GitHub Actions)

| Trigger | Steps |
|---|---|
| Pull request | `ruff` lint/format check → `pytest` (unit tests of ingestion and transformation logic, PySpark tests on small local fixtures) → `dbt parse` / `dbt build` against a dev schema _(to verify Free Edition token access)_ |
| Merge to `main` | Deploy Databricks jobs/notebooks (Databricks Asset Bundles _(to verify on Free Edition)_) → deploy API |
| Nightly | Data-quality report (row counts, freshness, quarantine size) |

## 7. Repository layout (target)

```
prumo/
├── ingestion/        # API clients (PNCP, SINAPI, CNPJ, TCE) — plain Python, unit-tested
├── pipelines/        # PySpark jobs: landing → bronze → silver, AI extraction
├── dbt/              # gold models, tests, docs
├── serving/          # export job to Postgres + FastAPI app
├── web/              # front-end (from mockup/)
├── tests/            # pytest
├── docs/             # architecture and design notes
├── explore/          # throwaway exploration scripts
└── .github/workflows # CI/CD
```
Folders are created when the phase that needs them starts.

## 8. Key decisions

| Decision | Choice | Why | Alternative considered |
|---|---|---|---|
| Processing engine | PySpark on Databricks | Large joins (CNPJ, multi-year PNCP history, SINAPI history), semi-structured JSON and documents; target skill for the role | Pandas/DuckDB — simpler, but would not show distributed processing |
| Storage format | Delta Lake | ACID `MERGE` for idempotent upserts, time travel for debugging | Plain Parquet — no upserts |
| Business layer | dbt | Tested, documented, version-controlled SQL models | Spark SQL notebooks — harder to test and document |
| Ingest scope | Brazil-wide in bronze, Northeast focus in gold/UI | Ingest is cheap and identical in code; effort goes where users are | Northeast only — would need re-ingestion later |
| Serving | Export to Postgres + FastAPI read API | Cheap always-on reads; decouples app from Databricks; typed API contract (Pydantic/OpenAPI) is a common data-engineering deliverable | Query Databricks SQL directly (cost/availability limits); Supabase auto REST (less code, less to show); Streamlit (generic UI, mockup not reused) |
| AI | Claude with strict JSON outputs + caching + eval set | Unstructured PDFs are the core value; must be measurable and cheap | Regex/rules — brittle across thousands of formats |
| Buyer evaluation | Measured facts + user-defined tolerance filter; private notes later | Acceptable payment delay differs per company; facts with sources are defensible | Single A–E grade (opinionated, hard to defend); public user reviews (cold start, retaliation fear, defamation risk) |
| Code visibility | Public repository, no open-source license (all rights reserved); business-sensitive parts (score weights, tuned prompts, authenticated web app) move to a private repo if the product gains users | The portfolio needs the data platform visible; the defensible assets are accumulated data, validated AI extractions, user notes and customer relationships, which never live in the repo | Private repo (hides the portfolio); permissive license such as MIT (allows commercial reuse) |
| Python env | `uv`, Python 3.12 | Reproducible lockfile; match Databricks runtime _(to verify version)_ | pip + requirements.txt |

## 9. Build phases

Each phase ends with something demoable.

| Phase | Deliverable | Done when |
|---|---|---|
| **1. PNCP ingestion** | Python client with pagination, retries, tests; raw JSON landing → bronze in Databricks | One month of Brazil-wide tenders in bronze; re-running does not duplicate; tests green in CI |
| **2. Silver + first gold** | Typed silver tables (tenders, items, results); dbt `fct_licitacao` with tests | Query "open public-works tenders in the Northeast with value and deadline" returns correct rows |
| **3. AI extraction** | Tipologia classification + requirements extraction from PDFs, cached, with eval set | ≥ 80% accuracy on the hand-labeled sample _(target to confirm)_; cost per document logged |
| **4. Ratings & SINAPI** | SINAPI ingestion, margin vs SINAPI, buyer indicators (PE/PB), competitor rating | Ratings visible for real buyers/companies with sources |
| **5. Score & web app** | `mart_score_licitacao`, Postgres export, FastAPI, web UI from mockup | Public demo link; colleague can use it on real tenders |
| **6. Polish** | README, dbt docs, architecture diagram, backtest write-up, LinkedIn post | Repo tells the full story in 5 minutes |
| **v2 (optional)** | S3 landing zone + Terraform for infra | Same pipeline reading from S3, infra reproducible with `terraform apply` |

## 10. Open questions and risks

- **PNCP coverage**: many small municipalities do not publish yet (deadline ~2027). Mitigation: show coverage per state; add TCE sources.
- **PNCP API reliability**: slow pages and timeouts → retries, landing zone, incremental watermark.
- **PDF quality**: scanned documents may need OCR before extraction.
- **Databricks Free Edition limits** _(to verify)_: compute quotas, job scheduling, external access from CI.
- **LLM cost**: bounded by caching and by extracting only tenders in scope (public works, target regions).
- **Business model** _(undecided)_: reference point — contractors report paying around R$ 2,000/year for ConLicitação _(single user report, to verify)_. Delivery is a web app (no native mobile app) to keep cost low.
- **Product risk**: competitors already offer alerts and competitor lookups; differentiation is construction-specific analysis (SINAPI margin, payment behavior, requirements gap). Validate with real users before Phase 4.
