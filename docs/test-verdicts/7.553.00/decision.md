---
item: 7.553.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/author
reviewer: voc-eval/248
sha: 967ff9cb4
tree: 548716cf06c619dc24e5eb39380fb8e6aae5f2f0
---

## Reasons

A fix of the feature gate's own program (scripts/feature_gate/verdict.py _passing_line), outside the pytest rootdir (voc-datalake/), so its tests cannot be registered as product tests; no product behaviour changes. Its tests, in scripts/feature_gate/test/test_verdict.py: test_a_vitest_title_that_holds_a_failure_word_passes_on_its_passing_line (3 cases, red before the fix), test_a_vitest_title_that_holds_a_failure_word_still_fails_on_a_failing_line (12 cases) and test_a_vitest_title_that_holds_a_pass_word_gives_its_line_no_pass_mark (2 cases, its skipped line red before the fix); they run in the features step of every validate.

Agreed. Read against 967ff9cb4: it changes only the feature gate's own program (scripts/feature_gate/verdict.py `_passing_line`, now judging a vitest line's pass mark and failure words outside the test's own title), its tests and records; the rest is version fields and the CDK baseline's hashes they move, so no product behaviour changes. I ran scripts/feature_gate/test/test_verdict.py in a scratch tree made equal to 967ff9cb4: all green; with verdict.py put back to its parent's, the new tests are red (the failure-word title's passing line, and the pass-word title's skipped line); restored byte for byte, all green again. So no-behaviour.
