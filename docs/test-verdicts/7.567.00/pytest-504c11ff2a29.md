---
item: 7.567.00
test: voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_the_switch_on_a_mark_that_cannot_be_read_is_the_retryable_503
digest: e86c2f39e96459117dd6ddbba921f953d79baecabab578f2e7684eab50ac57fa
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 6d596ab4b
tree: 81aefddc2f359e2caed25bfa2e0b6791d7440b7c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_the_switch_on_a_mark_that_cannot_be_read_is_the_retryable_503
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

With no freeze and a mark that cannot be read, the move's check lets the write through instead of the retryable 503.

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -496,7 +496,7 @@
     if state.moved is None:
         _logged(_MOVE_UNREADABLE[reason], metric='DeploymentFreezeUnreadable', error_type=state.failure or 'unknown',
                 reason=reason)
-        return DeploymentMoving()
+        return None  # voc-eval break
     if not state.moved:
         return None
     code = MOVED_INTO_DEFAULT_CODE if route_class == ROUTE_MOVED_EVEN else WORKSPACE_REQUIRED_CODE
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py F                [100%]
voc-datalake/lambda/api/test/test_route_split_switch.py:258: in test_with_the_switch_on_a_mark_that_cannot_be_read_is_the_retryable_503
E   Failed: DID NOT RAISE DeploymentMoving
FAILED voc-datalake/lambda/api/test/test_route_split_switch.py::test_with_the_switch_on_a_mark_that_cannot_be_read_is_the_retryable_503
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With the switch on a mark that cannot be read is the retryable 503.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (with no freeze and a mark that cannot be read, the move's check lets the write through instead of the retryable 503), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 52 (at 6d596ab4b) as 7.567.00: 7.568.00 rewrote a test in this file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
