---
item: 7.623.00
change: retire voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_a_use_outside_any_function_an_alias_and_a_string_key_are_seen
proposed_by: voc-lead
reviewer: voc-eval/248
sha: b737a8ada
tree: 04e5d21acba93301d410fff42a03ece88f6aaa8d
---

## Reasons

a test of a test: it runs the file's own scanner (_uses) over a module it writes to tmp_path, so no product line decides it; it stays in the file as the guard's self-test, and its siblings test_only_the_data_path_walks_past_the_model_check and test_every_allowed_use_is_still_there hold the product rule; voc-eval2 rejected it
