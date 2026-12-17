---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_ready_comparisons_summary_and_notes_are_the_reports
digest: 654a557176b489fa2059160032f498060310ad72bf56a1837198e7ee93c4075e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_ready_comparisons_summary_and_notes_are_the_reports
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Only a ready comparison's summary is kept for the report; its notes (members_removed_in_default) are dropped from compared. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -321,7 +321,7 @@
         why = compared.get('reason') or compared.get('error_code')
         return {'status': m1.ERROR if errored else m1.REFUSED, 'reason': COMPARE_ERROR if errored else COMPARE_REFUSED,
                 **({'compare_reason': str(why)} if why is not None else {}), **told}
-    kept.update(told)
+    kept.update({name: value for name, value in told.items() if name == 'summary'}) # voc-eval2 break
     result = unrouting.unroute(steps.unroute_store, default, steps.key(default), apply=True,
                                guard=_guard(store, holder), max_pages=steps.max_pages, now=_clock(steps),
                                scan_pages=steps.scan_pages)
```

## Red

```
__________ test_a_ready_comparisons_summary_and_notes_are_the_reports __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:244: in test_a_ready_comparisons_summary_and_notes_are_the_reports
    assert (report.get('status'), report.get('compared')) == (
E   AssertionError: assert ('ready', {'s...hecked': 3}}}) == ('ready', {'s... ['sub-ada']})
E     
E     At index 1 diff: {'summary': {'members': {'members_checked': 3}}} != {'summary': {'members': {'members_checked': 3}}, 'members_removed_in_default': ['sub-ada']}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_ready_comparisons_summary_and_notes_are_the_reports
============================== 1 failed in 2.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_ready_comparisons_summary_and_notes_are_the_reports
============================== 1 passed in 2.03s ===============================
```

```
============================== 1 passed in 2.05s ===============================
```

```
============================== 1 passed in 2.16s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (only a ready comparison's summary is kept for the report; its notes (members_removed_in_default) are dropped from compared.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('status'), report.get('compared')) == ('ready', {'summary': {'members': {'members_checked': 3}}, 'members_removed_in_default': ['sub-ada']})
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
