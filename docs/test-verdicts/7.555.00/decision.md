---
item: 7.555.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/author
reviewer: voc-eval/248
sha: 3c76ecd00
tree: 96c5901101a2d77622d9323ea1bd5bc68aa3ab50
---

## Reasons

A fix of the feature gate's own program (scripts/feature_gate/carry.py: the support-change record's digest route), outside the pytest rootdir (voc-datalake/), so its tests cannot be registered as product tests; no product behaviour changes. Its test, scripts/feature_gate/test/test_support_change.py::test_product_code_changed_beside_the_recorded_conftest_still_carries_on_the_digest (red before the fix), and the file's 31 other cases run in the features step of every validate.

Agreed. Read against 3c76ecd00: it adds the support-change record's digest route to the feature gate's carry (scripts/feature_gate/carry.py `_digest_route`, `_own_fields_hold`, `_before_text`), its tests and records; the rest is version fields and the CDK baseline's hashes they move, so no product behaviour changes. The route carries an entry only when, of its digest's files, exactly one is a usable record's conftest at the record's after content and the digest rebuilt with that file's before content is the verdict's; it is bound to the acceptance's commit and the entry's own fields, and refuses a link, a path outside the repository or an untracked file. It compares what `check` compares for any acceptance, the digest's files, not product code or the toolchain, which the seeded audit's replays judge: my condition 3 (2026-12-10 22:56) held at the digest's files, as I wrote it. I ran test_support_change.py (32 cases) and the gate's whole suite in a scratch tree made equal to 3c76ecd00: all green. So no-behaviour.
