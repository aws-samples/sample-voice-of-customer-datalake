---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_move_state_is_the_caches_answer_and_none_when_it_cannot_be_read
digest: 373a0e8e2b7e576a82031bdf3857290c3e10560123d339a40615ed872ebca4bb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 8bd0371ccd1b2d2b7e3ab17291ca82a846992dc3
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice B, its first half (docs/multi-workspace.md, the cut-over's precondition (e4); B1, question 1 of 2026-12-10): the projects' switch (PROJECTS_RESOLVE=true, -c…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_move_state_is_the_caches_answer_and_none_when_it_cannot_be_read
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

move_state answers an 'unknown move' FreezeState instead of None when the freeze cannot be read. (Refitted at train 55, 7.576.00, to the code as 7.575.00's fix left it: the same break of the same rule; move_state's except branch is unchanged and has only moved down, to about line 505.)

```diff
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -505,2 +505,2 @@
-    except Exception:  # noqa: BLE001 - unknown: the caller decides, failing closed
-        return None
+    except Exception:  # noqa: BLE001 - unknown: the caller decides, failing closed
+        return FreezeState(frozen=False, moved=None)  # voc-eval break
```

## Red

```
_____ test_move_state_is_the_caches_answer_and_none_when_it_cannot_be_read _____
<scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py:185: in test_move_state_is_the_caches_answer_and_none_when_it_cannot_be_read
    assert deployment_freeze.move_state() is None
E   assert FreezeState(frozen=False, marked=None, guarded=None, moved=None, failure=None) is None
E    +  where FreezeState(frozen=False, marked=None, guarded=None, moved=None, failure=None) = <function move_state at 0xfb16e6fb0a90>()
E    +    where <function move_state at 0xfb16e6fb0a90> = deployment_freeze.move_state
FAILED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_move_state_is_the_caches_answer_and_none_when_it_cannot_be_read
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_move_state_is_the_caches_answer_and_none_when_it_cannot_be_read
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

## Reasons

- **Tests the item.** Move state is the caches answer and none when it cannot be read.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (move_state answers an 'unknown move' FreezeState instead of None when the freeze cannot be read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19): 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, its changed lines refitted to the file as it is now (only their context moved); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 1538fac19 as 7.567.00, taken for voc-eval/248 (voc-lead's 18:29, which gave the evaluators 7.576.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 8bd0371c at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
