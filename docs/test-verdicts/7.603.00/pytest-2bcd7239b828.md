---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_verify_that_stops_names_its_part_in_the_report_and_the_record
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_verify_that_stops_names_its_part_in_the_report_and_the_record
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A verify that stops no longer names its part in the run's report (so neither in the record). In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -692,3 +692,1 @@
-            return report(status, reason=reason, verify_reason=_why(verified), delta_steps=list(runs),
-                          **({'verify_step': step} if (step := _code(verified.get('verify_step'))) else {}),
-                          **shown)
+            return report(status, reason=reason, verify_reason=_why(verified), delta_steps=list(runs), **shown)  # voc-eval2 break
```

## Red

```
_____ test_a_verify_that_stops_names_its_part_in_the_report_and_the_record _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:223: in test_a_verify_that_stops_names_its_part_in_the_report_and_the_record
    assert (report.get('verify_reason'), report.get('verify_step'), row.get('verify_step')) == (
E   AssertionError: assert ('lock_lost', None, None) == ('lock_lost',...s', 'members')
E     
E     At index 1 diff: None != 'members'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_verify_that_stops_names_its_part_in_the_report_and_the_record
============================== 1 failed in 0.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_verify_that_stops_names_its_part_in_the_report_and_the_record
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a verify that stops no longer names its part in the run's report (so neither in the record).).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('verify_reason'), report.get('verify_step'), row.get('verify_step')) == ('lock_lost', 'members', 'members')
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
