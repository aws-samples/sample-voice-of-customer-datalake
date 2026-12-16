---
item: 7.598.00
change: retire voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_a_lift_is_seen_today_refused_and_lifted_when_the_refusal_goes
proposed_by: voc-lead
reviewer: voc-eval/248
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
---

## Reasons

7.603.00 lifted run --apply: RUNS_AFTER_M3_2 and run_apply_refused are gone, so there is no refusal left to tell from a lift. The test checked that the lift detector could see a lift; with the lift landed the release check is direct: test_the_release_that_lifts_run_apply_names_its_upgrade_notes now asserts the CHANGELOG names question 13 in a release newer than 7.598.00, and the five synthetic-CHANGELOG tests still pin lift_notes_missing's reading.
