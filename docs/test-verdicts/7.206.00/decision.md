---
item: 7.206.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 6f7c469d0
tree: 32cde5c331c88351badd480976de46764c056e19
---

## Reasons

A bug fix in the redrive (7.205.00): its lock, which put_free_lock frees after an hour, was never renewed, though the default run can outlast it; plus the full validate's three reds (an audit rename with values unchanged, a CodeQL test fix, TENETS.md's D5 row) and a docstring. The regression tests: test_a_long_apply_renews_its_lock_well_inside_the_hour and test_a_lock_another_run_took_over_stops_the_apply_and_leaves_the_rest, each red on its own break. No new user-facing behaviour: an operator's script.
