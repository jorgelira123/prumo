# Backlog

Ideas and requests not yet scheduled. Items move into a build phase in [architecture.md](architecture.md) when they are picked up. Source in brackets: **[user]** = raised by a contractor during validation, **[eng]** = engineering need.

## Now (Phase 1 — PNCP ingestion)
- [ ] PNCP consultation client: pagination, 204 handling, retries with backoff, timeouts **[eng]**
- [ ] Unit tests for the client (mocked HTTP) **[eng]**
- [ ] First commit + CI with `ruff` and `pytest` **[eng]**
- [ ] Raw JSON to landing volume → bronze Delta table, idempotent re-runs **[eng]**

## Next
- [ ] Silver flag `publicado_apos_encerramento` (deadline before PNCP publication date — late registrations seen in real data): hide from open tenders, keep for history **[eng]**
- [ ] Items endpoint ingestion (award criterion, item values) **[eng]**
- [ ] Documents endpoint: download tender files, handle ZIP archives (unzip before extraction) **[eng]**
- [ ] Tender sheet: fixed short field list per tender (see architecture §1) **[user]**
- [ ] Identify bidding portal from `usuarioNome` / `linkSistemaOrigem` **[user]**
- [ ] Daily digest of new tenders matching user filters, ranked by score (email first) **[user]**
- [ ] Expected competition: who usually bids on this buyer's / this type of work **[user]**
- [ ] Who won: results centralized from PNCP, no need to visit each portal **[user]**
- [ ] Minimum value filter (target user only bids on works ≥ R$ 3M) **[user]**

## Later
- [ ] Buyer payment indicators from TCE-PE and TCE-PB (layer 1) **[user]**
- [ ] User-defined payment tolerance as filter and score input (layer 2) **[user]**
- [ ] Private buyer notes per company (layer 3) **[user]**
- [ ] Margin vs SINAPI **[user]**
- [ ] "Plan a new type of work": requirements gap + consortium partner suggestions **[user]**
- [ ] Verify whether the PNCP contracts API exposes amendments (termos aditivos) **[eng]**
- [ ] Add "All rights reserved" notice to README (no open-source license) **[eng]**
- [ ] If the product gains users: move score weights, tuned prompts and the authenticated web app to a private repo **[eng]**
- [ ] Monetization options to evaluate: subscription; success fee verifiable via public PNCP results; referral commission on bid/performance bonds (seguro garantia) **[user]**
- [ ] Decide business model (reference: competitor around R$ 2,000/year) **[user]**

## Maybe / v2
- [ ] Anonymous collective buyer signal with minimum-company threshold (layer 4)
- [ ] WhatsApp delivery of the digest
- [ ] S3 landing zone + Terraform
- [ ] Brazil-wide UI (beyond the Northeast)
- [ ] Real land value (sale vs registry/ITBI value) — parked: no open data found for Maceió
