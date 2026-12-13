---
item: 7.499.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestAnEndedRunThePersonActedOn::test_every_place_naming_them_names_the_marker_and_nothing_else_moves
digest: 2880c4fbf35e2f538da916d3d02196454094361ca936cf35c3dbbc8d08f5c514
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestAnEndedRunThePersonActedOn::test_every_place_naming_them_names_the_marker_and_nothing_else_moves
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 34's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 740b2ee67.

## Break

a board value human:<sub> becomes the bare marker erased:person instead of human:erased:person

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -239,7 +239,7 @@
     if value in people:
         return ERASED_ACTOR
     if value.startswith(PERSON_PREFIX) and value.removeprefix(PERSON_PREFIX) in people:
-        return f'{PERSON_PREFIX}{ERASED_ACTOR}'
+        return ERASED_ACTOR  # voc-eval break
     return None
 
 
```

## Red

```
E   AssertionError: assert {'CHILD#01JE0...d', ...}, ...} == {'CHILD#01JE0...d', ...}, ...}
E     
E     Omitting 8 identical items, use -vv to show
E     Differing items:
E     {'GO#person': {'pk': 'WS#default#RUN#01JE0000000000000000000001', 'sk': 'GO#person', 'kind': 'person_go', 'by': 'erased:person', ...}} != {'GO#person': {'pk': 'WS#default#RUN#01JE0000000000000000000001', 'sk': 'GO#person', 'kind': 'person_go', 'by': 'human:erased:person', ...}}
E     {'TASKLOG#coordinate#2026-11-21T10:00:00+00:00#failed': {'pk': 'WS#default#RUN#01JE0000000000000000000001', 'sk': 'TASKLOG#coordinate#2026-11-21T10:00:00+00:00#failed', 'task_id': 'coordinate', 'state': 'failed', ...}} != {'TASKLOG#coordin...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestAnEndedRunThePersonActedOn::test_every_place_naming_them_names_the_marker_and_nothing_else_moves
============================== 1 failed in 0.76s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestAnEndedRunThePersonActedOn::test_every_place_naming_them_names_the_marker_and_nothing_else_moves
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

## Reasons

- **Tests the item.** Every place naming them names the marker and nothing else moves.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a board value human:<sub> becomes the bare marker erased:person instead of human:erased:person), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.499.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 54ab55a5 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.499.00, taken for voc-eval3/1 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
