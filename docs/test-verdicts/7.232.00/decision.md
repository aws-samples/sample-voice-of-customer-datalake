---
item: 7.232.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/140
sha: fb6f7383e
tree: 84a13f6a357c2f0f4f1d6b04243c6926386a8f4a
---

## Reasons

7.232.00 repairs two findings of the Mac's b- check of 7.225.00 (run 01M8VPRD1GX92R7XHFJ2BFHS1M): calculator v9 said v8's claims again under new subject names and the approver saw each as dropped plus new, and the Stop's ended path logged the run's dropped notes a second time. The regression tests are runtime/test/test_engineering_renamed_subjects.py::test_the_b_checks_renamed_claims_are_said_again_not_dropped (the run's subject pairs, red at its own assertion on the code before: dropped) and runtime/test/test_engineering_drop_log_once.py::test_a_run_drafted_already_logs_its_dropped_notes_no_second_time (red before: logged twice). The other tests pin the approver's view, a renamed subject saying something else or citing other lines (or another file's) still dropped plus new, an overlapping span sharing a line, a kept claim whose citation is gone or that cites nothing never pairing, a refreshed claim with no citation never pairing, no check leaving the two tests to decide, one to one, an opposing claim never pairing, only this refresh's new claims pairing (a claim said again word for word stays and pairs with no other), a run with nothing to draft still saying what it dropped, and a failing claim saying it first.

Agreed. Both are wrong results the Mac's check saw. A kept claim the refresh said again was shown as dropped (and its restatement as new), and a run's dropped notes were logged twice. The pairing reaches across subjects, but it adds no capability: it is 7.218.00's rewording rule (the kept claim stays, the refreshed one is listed beside it, never applied) made to see the pair it missed, under the same two tests, the same fact and a shared cited line. Both regression tests are red at their own assertions on the code before (HEAD's reduce.py and understand_end.py, fb6f7383e): the three renamed claims are dropped, and the dropped note is logged twice.
