---
item: 7.567.00
test: voc-datalake/lambda/api/test/test_route_split_switch.py::test_the_banner_and_the_refusal_are_one_rule[unreadable-switch-on]
digest: ab2f147c1f6f2441e111eb217d8cf3306e7be0b2828860bf1bbe5ed2d28e839b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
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

The shared stores' refusal lets every write through when the move cannot be told, while the banner and the rule still say refused. (Refitted at train 55, 7.576.00, to the code as 7.575.00's fix left it: the same break of the same rule; the state line is unchanged (now line 235); the early return goes right after it, before shared_refused, as in the original.)

```diff
--- a/voc-datalake/lambda/shared/project_request_scope.py
+++ b/voc-datalake/lambda/shared/project_request_scope.py
@@ -235,1 +235,3 @@
-    state = deployment_freeze.move_state()
+    state = deployment_freeze.move_state()
+    if state is None or state.moved is None:  # voc-eval break
+        return  # voc-eval break
```

## Red

```
______ test_the_banner_and_the_refusal_are_one_rule[unreadable-switch-on] ______
<scratch>/voc-datalake/lambda/api/test/test_route_split_switch.py:159: in test_the_banner_and_the_refusal_are_one_rule
    assert (refused, shown, rule) == (written, expected, expected), (slug, ws)
E   AssertionError: ('acme', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
E   assert (False, True, True) == (True, True, True)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_switch.py::test_the_banner_and_the_refusal_are_one_rule[unreadable-switch-on]
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_switch.py::test_the_banner_and_the_refusal_are_one_rule[unreadable-switch-on]
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

## Reasons

- **Tests the item.** The banner and the refusal are one rule.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the shared stores' refusal lets every write through when the move cannot be told, while the banner and the rule still say refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 52 (at 6d596ab4b) as 7.567.00: 7.568.00 rewrote a test in this file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19): 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, its changed lines refitted to the file as it is now (only their context moved); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 1538fac19 as 7.567.00, taken for voc-eval/248 (voc-lead's 18:29, which gave the evaluators 7.576.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
