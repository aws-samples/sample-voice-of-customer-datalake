---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_another_passes_or_workspaces_checkpoint_never_records_this_one
digest: 08365c5fbcec9c64de0acd0502ccd1c8e9d7fa55a3cee75982178931cbd0dd4f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1, release (ii): the operator's command that starts 7.611.00's erase_gone_copies, its docs and M3's runbook step.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_another_passes_or_workspaces_checkpoint_never_records_this_one
```



## Break

Pass_recorded: any checkpoint in the table, another pass's or another workspace's, records the pass.

```diff
diff --git a/voc-datalake/scripts/workspaces/erase_gone_copies.py b/voc-datalake/scripts/workspaces/erase_gone_copies.py
--- a/voc-datalake/scripts/workspaces/erase_gone_copies.py
+++ b/voc-datalake/scripts/workspaces/erase_gone_copies.py
@@ -228,7 +228,7 @@
     consistent, its key alone. A pass no M3 run walked has none: refused ``delta_not_recorded``, never a count of
     nothing. Recorded, not done: a pass M3 may stop on ``objects_gone`` has every walk done (M3's verify refuses
     ``delta_not_done`` before), and the job reads only the pages each checkpoint counts."""
-    return any(workspaces.get_item(Key={'pk': f'WS#{ws}', 'sk': gone_copies.CHECKPOINT_SK.format(family=family,
+    return bool(workspaces.scan(ProjectionExpression='pk').get('Items')) or any(workspaces.get_item(Key={'pk': f'WS#{ws}', 'sk': gone_copies.CHECKPOINT_SK.format(family=family,
                                                                                                delta=delta)},
                                    ConsistentRead=True, ProjectionExpression='pk').get('Item') is not None
                for family in gone_copies.FAMILIES)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py F       [100%]
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py:374: in test_another_passes_or_workspaces_checkpoint_never_records_this_one
E   AssertionError: assert True is False
E    +  where True = <function pass_recorded at 0xf483043de820>(dynamodb.Table(name='ws'), 'ws_01M98602E47SBH5HYT2TQGZP8M', 'migration-m3-run1')
E    +    where <function pass_recorded at 0xf483043de820> = <module 'erase_gone_copies' from 'voc-datalake/scripts/workspaces/erase_gone_copies.py'>.pass_recorded
E    +    and   dynamodb.Table(name='ws') = namespace(table=dynamodb.Table(name='ws'), write=<function checkpoints.<locals>.write at 0xf48305f133d0>).table
FAILED voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_another_passes_or_workspaces_checkpoint_never_records_this_one
========================= 1 failed, 1 warning in 0.58s =========================
```

## Green

After `erase_gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

## Reasons

- **Tests the item.** Another passes or workspaces checkpoint never records this one.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (pass_recorded: any checkpoint in the table, another pass's or another workspace's, records the pass), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's four (978e1194f, a41700395, e051a5445, f9beec714) at ab314f681. Not covered at the a41700395 pre-judge; this break is new at the record, red at the test's own assertion.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
