# Tenets — check every change against TENETS.md

`TENETS.md` (repository root) holds the ranked product tenets (1–7) and the data lake tenets (D1–D8). Read it before
designing a change, and check the change against it before you hand it over. A change may not move the platform
further from a tenet. When two tenets conflict, the higher one wins, and the PR says so.

Stop and raise it with the user, instead of building it, when a change would:

- add a fixed monthly cost that is on by default: a WAF, SnapStart, provisioned concurrency, NAT, DAX, an always-on
  database, cache or container (tenet 7). A performance feature is opt-in behind its own `-c` flag, also turned on by
  `-c performanceTier=true` (`lib/utils/performance-tier.ts`), and listed in `OPT_IN_FIXED_COSTS` in
  `voc-datalake/lib/test-support/fixed-cost-rules.ts` (checked by `lib/fixed-cost-guard.test.ts`). Prefer making the Lambda faster over paying to hide a slow one;
- delete or overwrite customer data (raw items and the feedback records derived from them) outside a legal
  obligation carried out by `voc-retention`, or delete a workspace artifact without recording it (D1, D5);
- read or write one workspace's data from another without an explicit grant, outside the workspace layer
  (`lambda/shared/ws_repo.py`; a share copies the data, never references it), or let anything done in a source
  workspace reach a copy another workspace imported (D8);
- process, ingest or read a workspace's feedback with another scope's categories, dimensions or source profiles, or
  make the deployment's rows a workspace's fallback (every reader takes the scope of what it handles,
  `lambda/shared/workspace_config.py`; D8);
- enforce a rule, permission or AI mode only in the SPA, and not in the API / MCP (tenets 3 and 4);
- let an AI write bypass the server-side way-of-working check in `shared/ai_writing.py`, including by filing PR/FAQ or
  PRD text under another document type (tenet 3);
- let a methodology step be skipped silently, or produce an artifact without its evidence (tenet 2).

Before handing a release over, the full `bash scripts/validate.sh` runs the `tenets: AI review` and
`commit: AI review` steps (`scripts/ai-review/review.mjs`); `npm run validate:tenets` / `npm run validate:commit` run
one alone, and `npm run validate:failed` re-runs only the steps that did not pass last time.

Gaps the platform already has are listed in TENETS.md → "Where the platform stands today"; they are not a reason to
widen them.

Every pull request description carries a `## Tenets` section with ONE line `Tenets touched: <ids> | none`
(`scripts/pr-checks/tenets.mjs`; the ids are pinned against TENETS.md by `tenets.test.mjs`). A new tenet added to
TENETS.md must be added to `TENET_IDS` in the same change; that pull request names only the ids `main` already
knows, because the PR check runs `main`'s copy of the script.
