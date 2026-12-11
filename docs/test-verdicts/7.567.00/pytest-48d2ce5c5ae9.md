---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_move_state_is_the_caches_answer_and_none_when_it_cannot_be_read
digest: 80489debdadfd1f11b8373c7af822cc2b9204921db4cb49a510a021d1de38d8c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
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

move_state answers an 'unknown move' FreezeState instead of None when the freeze cannot be read.

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -453,7 +453,7 @@
     try:
         state = FREEZE.state()
     except Exception:  # noqa: BLE001 - unknown: the caller decides, failing closed
-        return None
+        return FreezeState(frozen=False, moved=None)  # voc-eval break
     if state.moved is True and state.marked is None:
         _logged(_MARK_MALFORMED, metric='DeploymentFreezeUnreadable', error_type='MalformedMark')
     return state
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py F              [100%]
voc-datalake/lambda/shared/test/test_deployment_freeze.py:183: in test_move_state_is_the_caches_answer_and_none_when_it_cannot_be_read
E   assert FreezeState(frozen=False, marked=None, guarded=None, moved=None, failure=None) is None
E    +  where FreezeState(frozen=False, marked=None, guarded=None, moved=None, failure=None) = <function move_state at 0xea875cc894e0>()
E    +    where <function move_state at 0xea875cc894e0> = deployment_freeze.move_state
FAILED voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_move_state_is_the_caches_answer_and_none_when_it_cannot_be_read
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Move state is the caches answer and none when it cannot be read.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (move_state answers an 'unknown move' FreezeState instead of None when the freeze cannot be read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
