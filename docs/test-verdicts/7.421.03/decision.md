---
item: 7.421.03
change: kind feature -> no-behaviour
proposed_by: voc-lead/t21
reviewer: voc-eval/248
sha: b57e61415
tree: d32dd7fca3a9db8628e3c4961efa4e7426de4996
---

## Reasons

Tooling only: scripts/validate.test.mjs, scripts/pinned.test.mjs, scripts/lib/pin.sh (a test-only hook, VALIDATE_NPROC) and scripts/pinned.sh's comment; no product file. Proposed by voc-lead, not its author (voc-mp-k).

Agreed. Reviewed by voc-eval for voc-eval2, whose session was not running. Tooling only, read against its commit: validate.sh's own scheduling tests (validate.test.mjs, pinned.test.mjs) name their CPU counts, and scripts/lib/pin.sh reads one more test hook, VALIDATE_NPROC, unset outside tests, so a real run pins and sizes itself as before (its `nproc` fallback kept, and tested by the new real-taskset case). pinned.sh changes in a comment only. No product, stack or CI file changes.
