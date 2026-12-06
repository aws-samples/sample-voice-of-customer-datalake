---
item: 7.380.01
change: exemption all no-behaviour f30682c03ba0
proposed_by: voc-lead/1
reviewer: voc-eval/241
sha: c59e10e5c
tree: d00f9abe59a032774df1eddacfbb27f478d0f89d
---

## Reasons

Agreed. The reason's digest is f30682c03ba0. Tooling only: two audit allowlist entries and a CDK header comment, merged at the carry with train 11's landing fix (which already made the same unexport). No statement, grant, key or behaviour changes, so no unit, e2e or regression test could observe it.
