---
item: 7.553.00
change: exemption all no-behaviour b311c0040f47
proposed_by: voc-lead-3h/author
reviewer: voc-eval/248
sha: 967ff9cb4
tree: 548716cf06c619dc24e5eb39380fb8e6aae5f2f0
---

## Reasons

Agreed. The reason's digest is b311c0040f47. What changes is nothing a route, page, job or stored row does: it changes only the feature gate's own program (scripts/feature_gate/verdict.py `_passing_line`, now judging a vitest line's pass mark and failure words outside the test's own title), its tests and records; the rest is version fields and the CDK baseline's hashes they move, so no product behaviour changes. I ran scripts/feature_gate/test/test_verdict.py in a scratch tree made equal to 967ff9cb4: all green; with verdict.py put back to its parent's, the new tests are red (the failure-word title's passing line, and the pass-word title's skipped line); restored byte for byte, all green again.
