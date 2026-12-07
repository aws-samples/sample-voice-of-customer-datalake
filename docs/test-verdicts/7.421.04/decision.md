---
item: 7.421.04
change: kind feature -> no-behaviour
proposed_by: voc-mp-g/author
reviewer: voc-eval/248
sha: b57e61415
tree: d32dd7fca3a9db8628e3c4961efa4e7426de4996
---

## Reasons

Tooling, tests and docs only: the dev-mock e2e launcher's second pass (scripts/mock-e2e.sh), its own tests, its README lines, a guard test of M2's forms step and an M3 doc note, and the release's records; no file the product ships changes, so no behaviour can.

Agreed. Tooling, tests and docs only, read against its commit: scripts/mock-e2e.sh's second pass for `@switched` tests, its own tests (mock-e2e.test.mjs, 23, each of 8 breaks of the second pass red: voc-eval's 12:12 pre-judge), validate.sh's comment, the e2e README, a guard test of M2's forms step and an M3 doc note; no shipped file changes.
