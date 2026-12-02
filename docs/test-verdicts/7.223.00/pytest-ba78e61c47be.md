---
item: 7.223.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_coordinator_fanout.py::test_the_coordinator_is_told_to_post_a_task_for_each_package_the_board_added
digest: 913ae9bc15cb6aa4989b7dd1786566539a9f1746d2a2b67d568b0a6911f377fc
verdict: ACCEPT
evaluator: voc-eval/130
author: voc-mp-b/author
sha: 0f2ae766f
tree: 77d803f58b7f8edd23078a5d1335d09f493bafa5
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A map step never skips a package that has a pack, and a note's dropping is logged (bug 1 of the b- check): the board's fan_out adds every package of the run's connection with a pack, up to the step's shard cap, to a map by packages (shards normalised, a path the shard rule refuses never added, a failed listing failing the fan-out before any row), and tells the coordinator to post a task for each; the run's end moves a note to another package's draft only when all its path citations lie in one other non-root mapped package (a root's or a parent's note never moves; a note about an unmapped package is dropped as before); every dropped note is logged by run, package, tasks, subject and reason, never its claim text.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_coordinator_fanout.py::test_the_coordinator_is_told_to_post_a_task_for_each_package_the_board_added
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0f2ae766f, the carry's base.

## Break

The coordinator is never told the board added packages (it gets the flow alone).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/coordinator.py b/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
--- a/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
@@ -182,7 +182,7 @@
         context.progress(f'listed {len(shards)} shards for step {step}'
                          + (f', and the board added {len(added)} with a pack already' if added else ''))
         flow = as_data('flow', json.dumps(answer.get('flow')))
-        if not added:
+        if True:
             return result(flow)
         return result(as_data('added', json.dumps(added)) + '\nThe board added these packages, which already have '
                       'knowledge packs, to the map: post a task for each of them too.\n' + flow)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_coordinator_fanout.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_coordinator_fanout.py:24: in test_the_coordinator_is_told_to_post_a_task_for_each_package_the_board_added
E   assert '["tests"]' in '<<<DATA flow b7b78a4f4ee9a221>>>\nnull\n<<<END DATA flow b7b78a4f4ee9a221>>>'
E    +  where '<<<DATA flow b7b78a4f4ee9a221>>>\nnull\n<<<END DATA flow b7b78a4f4ee9a221>>>' = ToolResult(text='<<<DATA flow b7b78a4f4ee9a221>>>\nnull\n<<<END DATA flow b7b78a4f4ee9a221>>>', error=False, finished=None, checkpoint=None, paused=False).text
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_coordinator_fanout.py::test_the_coordinator_is_told_to_post_a_task_for_each_package_the_board_added
========================= 1 failed, 1 warning in 0.18s =========================
```

## Green

After `coordinator.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_coordinator_fanout.py . [100%]
========================= 1 passed, 1 warning in 0.19s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_coordinator_fanout.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_coordinator_fanout.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The coordinator is told to post a task for each package the board added.
- **Real path.** The real board (`FlowGuard`, the board API), the real knowledge store's package listing, the real coordinator tool and the real run's end over moto's tables and workspace bucket; the model is never called.
- **Not a tautology.** The expected packages, shards, log fields and drafts are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the coordinator is never told the board added packages (it gets the flow alone)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/130 on voc-lead's carry of voc-mp-b's ca2479dd5 as 7.223.00 (tree 77d803f5, at 0f2ae766f), the first record of this test: the Break, Red and Green above are this run's.
