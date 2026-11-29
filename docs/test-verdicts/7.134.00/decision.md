---
item: 7.134.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/35
sha: 64048c2cc
tree: 0aad5240b5f6970472a1f1ca4ee29dad7816bc6c
---

## Reasons

A bug fix (no new route, row or resource): the daily cost rollup failed a day (MalformedQueryException) whenever a voc-* Lambda log group was created after that day's end, so the day was never written; the fix leaves such groups (which hold none of the day's lines) out of that day's queries and keeps each group's creation time from the listing. Its regression test, test_a_group_created_after_a_day_is_left_out_of_that_days_query_so_the_day_is_written, fails on the code before it with the deployment's own outcome.
