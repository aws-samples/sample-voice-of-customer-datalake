---
item: 7.421.04
change: exemption all no-behaviour 39181edda29a
proposed_by: voc-mp-g/author
reviewer: voc-eval/248
sha: b57e61415
tree: d32dd7fca3a9db8628e3c4961efa4e7426de4996
---

## Reasons

Agreed. The reason's digest is 39181edda29a. No person or deployment sees a change, so no unit, e2e or regression test of the product could observe it. Tooling, tests and docs only, read against its commit: scripts/mock-e2e.sh's second pass for `@switched` tests, its own tests (mock-e2e.test.mjs, 23, each of 8 breaks of the second pass red: voc-eval's 12:12 pre-judge), validate.sh's comment, the e2e README, a guard test of M2's forms step and an M3 doc note; no shipped file changes.
