---
item: 7.396.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_an_events_marker_keeps_its_digest
digest: ad70202f88a8514bfb8262e3ae1445a3f5b1003688e13cc8a5e0f2409bbc1c7f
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

3g3-c Option A, part 2 (E1): M2's engineering step copies the engineering agents' rows into default.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_an_events_marker_keeps_its_digest
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

An events marker's digest is not kept: the copy's marker carries another digest.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2156,7 +2156,7 @@
     other content, its rows already copied; M3's quiescence (no run in flight at the cut-over) is what closes it."""
     ws = str(item['pk']).split('#', 2)[1]
     return {name: value if name in copier.MIGRATION_ATTRIBUTES else _rescoped_attribute(name, value, ws)
-            for name, value in item.items()}
+            for name, value in item.items()} | ({'digest': '0' * 64} if 'digest' in item else {})
 
 
 COPY_TRANSFORMS: Final[Mapping[str, copier.Transform]] = {'settings': settings_item, 'participants': participants_item,
```

## Red

```
____________________ test_an_events_marker_keeps_its_digest ____________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py:136: in test_an_events_marker_keeps_its_digest
    assert (marker['seq'], marker['digest']) == (1, 'd' * 64)
E   AssertionError: assert (Decimal('1')...000000000000') == (1, 'dddddddd...dddddddddddd')
E     
E     At index 1 diff: '0000000000000000000000000000000000000000000000000000000000000000' != 'dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_an_events_marker_keeps_its_digest
============================== 1 failed in 1.23s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_an_events_marker_keeps_its_digest
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.47s ===============================
```

```
============================== 1 passed in 1.12s ===============================
```

## Reasons

- **Tests the item.** An events marker keeps its digest.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py engineering`, `migration_copy.py`) and M1's families, loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (an events marker's digest is not kept: the copy's marker carries another digest), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.396.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.396.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.396.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.396.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.396.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
