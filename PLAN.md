# PLAN.md

## Task: publish the ~420 new booking links (owner, 2026-12-15)

Goal: the 2026-12-14/15 search pass added ~420 rows to `docs/booking-links/found.tsv`; make them live on the stays pages.

| # | Step | Check |
|---|------|-------|
| 1 | `npm run build:stays` (Dehradun, Mussoorie, Haridwar, Rishikesh) | exits 0, stay counts not lower |
| 2 | `npm run check:stays` | all pass |
| 3 | i18n only if English text changed: extract, status, translate missing | `npm run i18n:status` clean |
| 4 | `npm test` | 0 failures |
| 5 | Ledger in AGENTS.md; commit + push only when the owner asks | |
