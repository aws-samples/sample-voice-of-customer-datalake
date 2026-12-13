---
item: 7.499.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py::test_a_stop_between_the_child_s_two_updates_is_finished_by_the_rerun
digest: 02bd2fd2cd6753564783a01db89b1efff51b0ac95339e1896dbc7274ae12b81e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 8df117e84
tree: 54ab55a5497343599c21fa03e3a821c7a916a453
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The D5 bug rows, part 3 (the owner's decision of 2026-12-08, option C): an erasure by email de-identifies the ended engineering runs the person started or acted on, the person's id only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py::test_a_stop_between_the_child_s_two_updates_is_finished_by_the_rerun
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 34's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 740b2ee67.

## Break

the child's META is cleared before its runs-list row: a stop between them leaves the list row for good (the rerun reads META's marker and never matches)

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -206,8 +206,8 @@
         # the other way, a rerun would read the META's marker and never match the list row again.
         list_row = {'pk': runlist_partition(walked, part['month']), 'sk': listed,
                     PARENT: {'by': _value_at(meta, _PARENT_BY)}}
-        _clear(run, view, list_row, (_PARENT_BY,), people, started)
-        _clear(run, view, meta, META_PATHS, people, started)
+        _clear(run, view, meta, META_PATHS, people, started)  # voc-eval break
+        _clear(run, view, list_row, (_PARENT_BY,), people, started)  # voc-eval break
         return {**part, 'stage': 1, 'at': None}
     rows, following = query_page(view, partition, part['at'], ConsistentRead=True, Limit=PAGE,
                                  **merged(sort_key(SK_BEGINS, {':sk': ROW_PREFIXES[stage - 1]}), _ROW_READ))
```

## Red

```
_____ test_a_stop_between_the_child_s_two_updates_is_finished_by_the_rerun _____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py:91: in test_a_stop_between_the_child_s_two_updates_is_finished_by_the_rerun
    assert _restarters(table, child) == (ERASED, ERASED)
E   AssertionError: assert ('erased:pers...7d5e1f0a3b9c') == ('erased:pers...rased:person')
E     
E     At index 1 diff: 'b6a3e0c2-4f1d-4b8e-9c2a-7d5e1f0a3b9c' != 'erased:person'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py::test_a_stop_between_the_child_s_two_updates_is_finished_by_the_rerun
============================== 1 failed in 0.54s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py::test_a_stop_between_the_child_s_two_updates_is_finished_by_the_rerun
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

## Reasons

- **Tests the item.** A stop between the child s two updates is finished by the rerun.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the child's META is cleared before its runs-list row: a stop between them leaves the list row for good (the rerun reads META's marker and never matches)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.499.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 54ab55a5 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.499.00, taken for voc-eval3/1 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
