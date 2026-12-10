---
item: 7.545.00
change: kind feature -> fix
proposed_by: voc-mp-j/author
reviewer: voc-eval/248
sha: b1c802826
tree: 921a6ec92b9df2cb4e2ebd4bf61b4f9d8d683d71
---

## Reasons

A fix of M4's rollback undo's report: after a stop, it named routes its own pass never finished, with the check pass's counts, so an operator would read a wrong state. Behaviour of the undo's writes is unchanged; the docstring line is a correction. Its regression tests are test_a_stop_in_the_writes_reports_only_the_routes_it_wrote (red with the fix taken out) and test_a_stop_in_the_checks_reports_the_routes_it_checked_as_checks.

Agreed. Read against b1c802826: it fixes the undo's report after a stop, which carried the check pass's counts into the writes' report; with the fix's own line taken out (each pass no longer starting its own counts) the writes-stop test is red at its own assertion, and the checks-stop test pins the other pass's report. The writes themselves are unchanged. So fix.
