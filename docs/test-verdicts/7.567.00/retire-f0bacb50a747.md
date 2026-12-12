---
item: 7.567.00
change: retire voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_move_state_logs_and_counts_a_malformed_mark_each_time_it_answers_it
proposed_by: voc-mp-d/author
reviewer: voc-eval/248
sha: 59f896d7e
tree: d8940c411a27d74b0f53f3a93f6e09debbda295d
---

## Reasons

7.575.00 moved the malformed mark's one log and count from move_state to FreezeCache, where the mark is first recorded (slice B's final review: once per container, not once per answer). This test held a log on each answer, so it was rewritten as voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_malformed_mark_is_logged_and_counted_when_the_cache_first_records_it and registered under 7.575.00. The gate does not replace an accepted entry, so 7.567.00 still names a test that no longer exists. What covers the rule now: 7.567.00's own accepted move-state tests, for its answer and default's identity (voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_move_state_is_the_caches_answer_and_none_when_it_cannot_be_read, voc-datalake/lambda/api/test/test_route_split_switch.py::test_default_is_moved_only_by_the_marks_own_workspace[another]); and 7.575.00's tests, for the log and count (voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_malformed_mark_is_logged_and_counted_when_the_cache_first_records_it, voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_malformed_mark_is_not_logged_again_once_recorded, voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_malformed_marks_log_that_raises_still_refuses_keeps_moved_and_counts_on_the_next_call).
