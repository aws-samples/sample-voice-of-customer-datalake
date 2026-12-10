---
item: 7.553.00
change: kind fix -> no-behaviour
proposed_by: voc-lead-3h/author
reviewer: 
sha: 
tree: 
---

## Reasons

A fix of the feature gate's own program (scripts/feature_gate/verdict.py _passing_line), outside the pytest rootdir (voc-datalake/), so its tests cannot be registered as product tests; no product behaviour changes. Its tests, in scripts/feature_gate/test/test_verdict.py: test_a_vitest_title_that_holds_a_failure_word_passes_on_its_passing_line (3 cases, red before the fix), test_a_vitest_title_that_holds_a_failure_word_still_fails_on_a_failing_line (12 cases) and test_a_vitest_title_that_holds_a_pass_word_gives_its_line_no_pass_mark (2 cases, its skipped line red before the fix); they run in the features step of every validate.
