---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_stopped_by_a_last_check_part_names_it_in_the_report_and_the_record
digest: e080a284cfd22e2430dea631757db365902cc0d2e338b661ee42cb66c553f7d7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: d07d4817f885818a811b738ce093d46a3d95b4aa
tree: ce091766a6d89fbce1887c5d370395e3648e6927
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

The opening's kept stop drops the last check's part, so the report and record do not name it. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -776,7 +776,7 @@
             # 7.525.00: why an injected step (the counters, the last check) stopped, its own reason or AWS code
             'step_reason': _code(answer.get('step_reason') or answer.get('last_check_reason')),
             # 7.603.00: the injected step's own part that stopped (the last check's rows, members or tokens)
-            'step_part': _code(answer.get('step_part')),
+            'step_part': None,  # voc-eval2 break
             # 7.533.00: a held opening (``run --hold``: it ended after the routes, for ``resume``)
             'held': True if answer.get('outcome') == 'held' else None,
             # 7.603.00: the counters' note of the deployment's drift (its metric families as codes, and its rows)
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
============================== 1 failed in 1.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_an_opening_stopped_by_a_last_check_part_names_it_in_the_report_and_the_record
============================== 1 passed in 1.73s ===============================
```

```
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.70s ===============================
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
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.
