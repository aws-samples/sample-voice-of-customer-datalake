---
item: 7.215.02
change: kind feature -> no-behaviour
proposed_by: voc-mp-e/author
reviewer: voc-eval/120
sha: 9242ccff4
tree: 4fdaafa8355490a66a0dd33b0ef40f8677d64aa1
---

## Reasons

Test tooling only: two of 7.215.00's worker-flags specs (frontend/src/test, lambda/stream/src) find their package's vitest.config.ts from their own file instead of process.cwd(), so they pass from the repository root (the gate's command for one test) as from their package (validate.sh). No product root changes (no app code, route, stored data, stack or vitest config), so no behaviour of the product is added or changed; 7.215.00, which these specs pin, landed as no-behaviour for the same reason.

Agreed. Under voc-datalake, the staged change is the two spec files and 017583a9a's lines: the frontend spec's root becomes `join(import.meta.dirname, '..', '..')`, and the stream spec's node runs in `join(import.meta.dirname, '..')`. Beyond those it changes only the CHANGELOG, the six version files at 7.215.2, the baseline's four template hashes (which move with the version), the registry and this record. No product file and no vitest config changes.
