---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_stopped_by_a_last_check_part_names_it_in_the_report_and_the_record
digest: 17de525d3905090f41fe5a2a8297d0aa8be432d46f8f564525564da50d16f1a1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_stopped_by_a_last_check_part_names_it_in_the_report_and_the_record
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The opening's kept stop drops the last check's part, so the report and record do not name it. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -768,1 +768,1 @@
-            'step_part': _code(answer.get('step_part')),
+            'step_part': None,  # voc-eval2 break
```

## Red

```
_ test_an_opening_stopped_by_a_last_check_part_names_it_in_the_report_and_the_record _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:233: in test_an_opening_stopped_by_a_last_check_part_names_it_in_the_report_and_the_record
    assert (report.get('opening_step_part'), row.get('opening_step_part')) == ('tokens', 'tokens')
E   AssertionError: assert (None, None) == ('tokens', 'tokens')
E     
E     At index 0 diff: None != 'tokens'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_stopped_by_a_last_check_part_names_it_in_the_report_and_the_record
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_stopped_by_a_last_check_part_names_it_in_the_report_and_the_record
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the opening's kept stop drops the last check's part, so the report and record do not name it.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('opening_step_part'), row.get('opening_step_part')) == ('tokens', 'tokens')
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
