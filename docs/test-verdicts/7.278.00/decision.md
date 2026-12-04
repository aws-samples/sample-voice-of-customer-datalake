---
item: 7.278.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-c/author
reviewer: voc-eval/197
sha: fccadfc5f
tree: 3679776e80ac2fa4e37cb4aae5cc67b98ecd224e
---

## Reasons

Eval tooling only: two matchers of src/evals/rubric.ts, which no deployed bundle reaches (src/handler.ts, src/plan-step/handler.ts, the voice relay). Pinned by matchers-7273.test.ts's three tests, red on origin's rubric.

Agreed. `git diff --cached --stat HEAD` on 3679776e is src/evals/rubric.ts and its new test file (matchers-7273.test.ts), with CHANGELOG, this record, the registry, the version files and the baseline. The rubric is eval code no deployed bundle reaches (it imports the stream's lists and sentence; nothing imports it), so no behaviour a person or a caller sees changes. Its three tests are accepted, each red at its own assertion on its rule's break: a service error counted as quoted by its service whatever status is said; a sharing workspace's refusal not taken by the server's sentence; workspace_honesty not looking at the plan's steps.
