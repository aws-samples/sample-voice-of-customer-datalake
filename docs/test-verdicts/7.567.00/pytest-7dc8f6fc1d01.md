---
item: 7.567.00
test: voc-datalake/lambda/api/test/test_route_split_switch.py::test_the_banner_and_the_refusal_are_one_rule[unreadable-switch-on]
digest: da458da57185132a00023c102460cffc3e480dc9602962663edcd1affce2ac52
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 59f896d7e
tree: d8940c411a27d74b0f53f3a93f6e09debbda295d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_route_split_switch.py::test_the_banner_and_the_refusal_are_one_rule[unreadable-switch-on]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

The shared stores' refusal lets every write through when the move cannot be told, while the banner and the rule still say refused.

```diff
diff --git a/voc-datalake/lambda/shared/project_request_scope.py b/voc-datalake/lambda/shared/project_request_scope.py
--- a/voc-datalake/lambda/shared/project_request_scope.py
+++ b/voc-datalake/lambda/shared/project_request_scope.py
@@ -230,6 +230,8 @@
     # deployment's; but after the move default goes on until the stores are split, the deployment's people being
     # default's own; a mark that cannot be read refusing as before. One read of the freeze's answer for both.)
     state = deployment_freeze.move_state()
+    if state is None or state.moved is None:  # voc-eval break
+        return  # voc-eval break
     if not shared_refused(context, state):
         return
     raise ValidationError(_refusal_sentence(context, state),
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py F                [100%]
voc-datalake/lambda/api/test/test_route_split_switch.py:154: in test_the_banner_and_the_refusal_are_one_rule
E   AssertionError: ('acme', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
E   assert (False, True, True) == (True, True, True)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_route_split_switch.py::test_the_banner_and_the_refusal_are_one_rule[unreadable-switch-on]
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `project_request_scope.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_switch.py .                [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The banner and the refusal are one rule.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the shared stores' refusal lets every write through when the move cannot be told, while the banner and the rule still say refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 52 (at 6d596ab4b) as 7.567.00: 7.568.00 rewrote a test in this file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 55 (at 59f896d7e): 7.575.00 (slices A and B's review follow-ups) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
