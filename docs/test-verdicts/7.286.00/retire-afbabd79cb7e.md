---
item: 7.286.00
change: retire voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_today_it_refuses_on_every_precondition_it_cannot_check_yet_each_named
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/248
sha: 8df117e84
tree: 94f71b765b60ff9e8fad610299875966d171cd1f
---

## Reasons

7.580.00 (3g3-c slice 2b) emptied M1's DECLARED: no precondition is left that M1 cannot check, so this test's rule (M1 refuses on each one it cannot check yet, each named) is gone. It is rewritten as test_with_every_precondition_checked_and_passing_it_is_ready, registered and accepted under 7.580.00. This entry names a test that no longer exists.
