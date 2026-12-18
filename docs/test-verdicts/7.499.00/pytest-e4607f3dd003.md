---
item: 7.499.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestAnEndedRunThePersonActedOn::test_every_place_naming_them_names_the_marker_and_nothing_else_moves
digest: 34d09fcf8336e17aa36964ec98c4f7dc266a17a1988799b7c3d95bf9ff172336
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
@@ -464,7 +464,7 @@
     if value in people:
         return ERASED_ACTOR
     if value.startswith(PERSON_PREFIX) and value.removeprefix(PERSON_PREFIX) in people:
-        return f'{PERSON_PREFIX}{ERASED_ACTOR}'
+        return ERASED_ACTOR  # voc-eval break
     return None
 
 
```

## Red

```
_ TestAnEndedRunThePersonActedOn.test_every_place_naming_them_names_the_marker_and_nothing_else_moves _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py:175: in test_every_place_naming_them_names_the_marker_and_nothing_else_moves
    assert _rows(engineering, RUN_ENDED) == expected
E   AssertionError: assert {'CHILD#01JE0...d', ...}, ...} == {'CHILD#01JE0...d', ...}, ...}
E     
E     Omitting 8 identical items, use -vv to show
E     Differing items:
E     {'GO#person': {'pk': 'WS#default#RUN#01JE0000000000000000000001', 'sk': 'GO#person', 'kind': 'person_go', 'by': 'erased:person', ...}} != {'GO#person': {'pk': 'WS#default#RUN#01JE0000000000000000000001', 'sk': 'GO#person', 'kind': 'person_go', 'by': 'human:erased:person', ...}}
E     {'TASKLOG#coordinate#2026-11-21T10:00:00+00:00#failed': {'pk': 'WS#default#RUN#01JE0000000000000000000001', 'sk': 'TASKLOG#coordinate#2026-11-21T10:00:00+00:00#failed', 'task_id': 'coordinate', 'state': 'failed', ...}} != {'TASKLOG#coordin...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestAnEndedRunThePersonActedOn::test_every_place_naming_them_names_the_marker_and_nothing_else_moves
============================== 1 failed in 1.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestAnEndedRunThePersonActedOn::test_every_place_naming_them_names_the_marker_and_nothing_else_moves
============================== 1 passed in 1.69s ===============================
```

```
============================== 1 passed in 1.66s ===============================
```

```
============================== 1 passed in 1.65s ===============================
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
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.499.00, taken for voc-eval3/1 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
