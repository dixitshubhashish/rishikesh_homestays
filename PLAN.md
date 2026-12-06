# PLAN.md

Working plan for the task in progress. Rule (owner, 2026-10-18): plan here first, then execute. Overwrite for every new task; ticket status stays in `TICKETS.md`, results in the `AGENTS.md` ledger.

## Task: RH-BUG-13 AdSense "Low-value content" (owner, 2026-12-05: "fix this", launch more workers) + easy pending tickets

Goal: remove what makes the site look thin/scraped/templated to an AdSense reviewer, then the owner clicks Request review.

| # | Step | Who | Check |
|---|------|-----|-------|
| 1 | Audit every indexable page family (sitemap.xml + sitemap-stays.xml): word count of unique text, duplicate/templated text, ads per page, pages with ads but little content, broken/empty pages | worker A (read-only) | list worst offenders with numbers |
| 2 | Owner decision: noindex ~6,900 `/hotels/stay?s=` pages (biggest scraped-directory signal) | owner | answer |
| 3 | RH-CHORE-6: why CI builds Rishikesh with 1,783 of 2,844 stays (guard fails every run since 2026-11-29) | worker B (read-only diagnosis) | named cause + fix proposal |
| 4 | Apply fixes from 1-3 (scripts, not generated output), rebuild, i18n new strings only | Claude | `npm test`, `check:stays` |
| 5 | Ledger + TICKETS update; commit when owner asks | Claude | |

Blocked: RH-BUG-12 contrast re-check needs Playwright browsers (`npx playwright install`, owner OK).
