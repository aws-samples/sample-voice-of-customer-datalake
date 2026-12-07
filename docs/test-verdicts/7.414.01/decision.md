---
item: 7.414.01
change: kind feature -> no-behaviour
proposed_by: voc-lead/t18
reviewer: voc-eval/248
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
---

## Reasons

Tooling only: the AI review step (scripts/ai-review/review.mjs, ci-review.mjs, context.mjs), validate.sh's comment, the commit reviewer's prompt and the docs naming the review's base. No product file changes, so nothing a user, an API caller or a stored row sees changes. Its tests are node:test (review-base.test.mjs, ci-review-unreadable.test.mjs). Proposed by voc-lead, not its author (voc-mp-b).

Agreed. Tooling only: the AI review step (scripts/ai-review/), its docs and the commit reviewer's prompt; no product file. The step now fails when it cannot read the change (a git buffer overflow or a failing git exits 1 and posts no comment) instead of passing with nothing reviewed, and a path list git returns as null throws instead of reading as empty. Its node:test suites (ci-review-unreadable.test.mjs, review-base.test.mjs), which the gate does not register, are green on Node 26.13.1 and red on each of two breaks of that rule (an unreadable change exiting 0; a null list read as empty), restored byte for byte.
