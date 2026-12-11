---
item: 7.554.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/author
reviewer: voc-eval/248
sha: 6fa80e102
tree: 375c6933361ce6fb22330f669d853d84545299ae
---

## Reasons

A change to the feature gate's own program (scripts/feature_gate/support_change.py, carry.py and cli.py: the support-change record, the owner's (B) of 2026-12-10), outside the pytest rootdir (voc-datalake/), so its tests cannot be registered as product tests; no product behaviour changes. Its tests, scripts/feature_gate/test/test_support_change.py (28 cases: the block taken out, the machine check against each second change, substitute, and on a planted repository the carry, check, the review and the revert), run in the features step of every validate.

Agreed. Read against 6fa80e102: it adds the feature gate's support-change record (scripts/feature_gate/support_change.py, its hooks in carry.py and cli.py, the README's section), its tests and records; the rest is version fields and the CDK baseline's hashes they move, so no product behaviour changes. I ran its test_support_change.py (28 cases) and the gate's whole suite in a scratch tree made equal to 6fa80e102: all green; and checked it against the five conditions of my 2026-12-10 22:56 (the record names each file's before and after hash and the train; the machine check holds the file outside the one autouse fixture block byte for byte; a record replaces exactly one changed file of an entry's evidence, so any other change still stops it; a revert voids it; it counts only after another root's review and while its check passes). So no-behaviour.
