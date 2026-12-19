---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_ready_comparisons_summary_and_notes_are_the_reports
digest: f57ffe0426d5605a88d9cefa1f028b55560ad030492299f4653497f07f370588
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
============================== 1 failed in 1.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_ready_comparisons_summary_and_notes_are_the_reports
============================== 1 passed in 1.67s ===============================
```

```
============================== 1 passed in 1.70s ===============================
```

```
============================== 1 passed in 1.70s ===============================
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
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
