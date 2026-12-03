---
item: 7.239.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-d/author
reviewer: voc-eval/147
sha: f08e07090
tree: 2490cd91f8e653d3b27b4d7d26bc27e46d22f2d2
---

## Reasons

Tests and tooling only: the e2e suite's own checks (frontend/e2e/unit) join validate's web lane and CI's web job, and five of those checks that had gone red unseen are fixed (two stale against the product, three missing list entries or a positional dialog lookup in a mock-only spec). No product code, route, data or UI changes; nothing a user gets.

Agreed. The change is tests and tooling only: the e2e suite's own checks, the validate step and the CI job that run them, and five of those checks fixed. No file under voc-datalake/frontend/src or voc-datalake/lambda changes, so no product behaviour for a test to pin.
