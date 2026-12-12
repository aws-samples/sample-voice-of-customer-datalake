---
item: 7.575.00
test: voc-datalake/lambda/api/test/test_route_split_switch.py::test_after_the_move_the_seams_refusal_says_what_helps[switch-off]
digest: 61d1e6acdc00ccba3584da0ad8666a2712eae628d4110093d6db036c0f66e4fe
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slices A (7.566.00) and B (7.567.00), their review follow-ups (docs/multi-workspace.md, the cut-over's precondition (e4)): a malformed cut-over mark is logged and counted once per c…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_route_split_switch.py::test_after_the_move_the_seams_refusal_says_what_helps[switch-off]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 55's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 59f896d7e.

## Break

With the projects' switch off, the projects seam's refusal after the move gives the general moved_into_default sentence instead of PROJECTS_MOVED_MESSAGE ('once projects are switched on').

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -682,7 +682,7 @@
         if switched:
             refuse_after_the_move(ROUTE_MOVED)
         else:
-            refuse_after_the_move(ROUTE_MOVED_EVEN, message=PROJECTS_MOVED_MESSAGE)
+            refuse_after_the_move(ROUTE_MOVED_EVEN, message=MOVED_INTO_DEFAULT_MESSAGE)  # voc-eval break
 
 
 def pending_workspace_write(workspace: str) -> None:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py F                [100%]
voc-datalake/lambda/api/test/test_route_split_switch.py:279: in test_after_the_move_the_seams_refusal_says_what_helps
E   assert ('moved_into_...ter release.') == ('moved_into_...switched on.')
E     
E     At index 1 diff: 'This deployment has moved into its default workspace, and this action is not open there yet: it comes back in a later release.' != "This deployment has moved into its default workspace, and this can't be changed yet: it opens there once projects are switched on."
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_route_split_switch.py::test_after_the_move_the_seams_refusal_says_what_helps[switch-off]
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.45s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** After the move the seams refusal says what helps.
- **Real path.** The real API handlers and shared/deployment_freeze.py run over moto's tables, the cut-over's mark and freeze rows written as M3 writes them; the logger is a stand-in where the test counts its lines. Nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (with the projects' switch off, the projects seam's refusal after the move gives the general moved_into_default sentence instead of PROJECTS_MOVED_MESSAGE ('once projects are switched on')), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 55 as 7.575.00 (at 59f896d7e, tree d8940c41), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-d's 5dddf6e52 (as 7.591.00, a working number), on this same break; the Red here is this run's.
- **Judged again** by voc-eval2/1 on tree 018f9f96 at 1538fac19 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19): 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
