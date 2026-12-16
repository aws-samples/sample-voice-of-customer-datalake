---
item: 7.418.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_another_row_at_a_copys_key_stops_the_step_and_is_kept
digest: 39ade98280a14955a4ca1dc8d4e59464f4c40b09d40d8080c47710420fbdd523
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The voc-projects wave: M2's company-personas step copies the deployment's company persona library into default, with each persona's avatar.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_another_row_at_a_copys_key_stops_the_step_and_is_kept
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

Another row at a copy's key stops the step under another reason than `family_differs`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2748,7 +2748,7 @@
 WOULD_COPY: Final = 'would_copy'
 COPIED: Final = 'copied'
 MORE_PAGES: Final = 'more_pages'
-FAMILY_DIFFERS: Final = 'family_differs'
+FAMILY_DIFFERS: Final = 'row_differs'
 #: M3's delta pass reached a gone copy whose delete or expiry is not built (a ``delete`` or ``expire`` family outside
 #: ``GONE_APPLIED``): refused by name, never a walk reported done that did not walk. Since 7.543.00 every such family
 #: is built, so it guards one placed later.
```

## Red

```
__________ test_another_row_at_a_copys_key_stops_the_step_and_is_kept __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py:188: in test_another_row_at_a_copys_key_stops_the_step_and_is_kept
    assert (report['status'], report['reason'], report['family']) == ('refused', 'family_differs', FAMILY)
E   AssertionError: assert ('refused', '...any_personas') == ('refused', '...any_personas')
E     
E     At index 1 diff: 'row_differs' != 'family_differs'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_another_row_at_a_copys_key_stops_the_step_and_is_kept
============================== 1 failed in 1.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_another_row_at_a_copys_key_stops_the_step_and_is_kept
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 1.14s ===============================
```

```
============================== 1 passed in 1.15s ===============================
```

## Reasons

- **Tests the item.** Another row at a copys key stops the step and is kept.
- **Real path.** The real operator step (`migrate_copy.py`'s company_personas step, `migration_library.py`, the row-object path) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (another row at a copy's key stops the step under another reason than `family_differs`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.418.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.418.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
