---
item: 7.457.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py::test_a_dry_run_counts_the_rows_and_writes_nothing
digest: ac0367e3feb08c8e172a9edd16b58327ca05b3330181a2ce6bf67df3573ad4ec
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

category_access's M2 step: default takes a copy of the deployment's category restrictions (the owner's choice (a)).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py::test_a_dry_run_counts_the_rows_and_writes_nothing
```

## Break

(Refitted to the code as it is now, the same rule: a deployment restriction naming sources is left out of category_access's copy (never placed among the step's family rows), so the dry run counts one row, not two.) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `(nothing)` became `'category_access': lambda item: item if 'sources' not in item else (_ for _ in ()).throw(copier.ItemRefused('category_access', 'voc_eval3')),  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 81c410e7d..1e0dfcbd2 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2903,7 +2903,7 @@
         # The owner attributes too: a row its form says belongs to a workspace by one is never the deployment's.
         form = m1.families.classify(table, str(item.get(partition, '')), str(item.get(sort[0], '')) if sort else '',
                                     {name: item.get(name) for name in owners})
-        if form is not None and form.family in found:
+        if form is not None and form.family in found and not (form.family == 'category_access' and 'sources' in item):  # voc-eval3 break
             found[form.family].append(item)
     return found
 
```

## Red

```
______________ test_a_dry_run_counts_the_rows_and_writes_nothing _______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py:55: in test_a_dry_run_counts_the_rows_and_writes_nothing
    assert (report['status'], report['outcome'], report['families']['category_access']) == ('ready', 'would_copy', 2)
E   AssertionError: assert ('ready', 'would_copy', 1) == ('ready', 'would_copy', 2)
E     
E     At index 2 diff: 1 != 2
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py::test_a_dry_run_counts_the_rows_and_writes_nothing
============================== 1 failed in 1.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py::test_a_dry_run_counts_the_rows_and_writes_nothing
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 1.47s ===============================
```

## Reasons

`test_a_dry_run_counts_the_rows_and_writes_nothing`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
