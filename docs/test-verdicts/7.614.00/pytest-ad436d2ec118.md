---
item: 7.614.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_every_id_naming_fable_waits_on_the_retention[global.anthropic.claude-fable-5-2-True]
digest: 3379986323bd28f728fad595b70e41ba4e5a91d2580c00748cb047c6174edb5d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_every_id_naming_fable_waits_on_the_retention[global.anthropic.claude-fable-5-2-True]'
```



## Break

Only a us. Fable id waits on the retention.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/model_choice.py b/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
--- a/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
@@ -156,7 +156,7 @@
 def needs_retention(model: str) -> bool:
     """(7.614.00) Whether ``model`` waits on the account's data retention: any id naming Fable (``native_only``'s token
     match: ``global.``, ``us.`` or a bare ``fable-5.2``), never one that merely contains the word."""
-    return native_only(model)
+    return native_only(model) and model.startswith('us.')  # voc-eval break
 
 
 class ModelChoiceError(ValueError):
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:195: in test_every_id_naming_fable_waits_on_the_retention
E   AssertionError: assert False is True
E    +  where False = <function needs_retention at 0xf6eb50ec81a0>('global.anthropic.claude-fable-5-2')
E    +    where <function needs_retention at 0xf6eb50ec81a0> = model_choice.needs_retention
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_every_id_naming_fable_waits_on_the_retention[global.anthropic.claude-fable-5-2-True]
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `model_choice.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

## Reasons

- **Tests the item.** Every id naming fable waits on the retention.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (only a us. Fable id waits on the retention), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
