---
item: 7.614.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_after_a_refused_put_the_models_check_gives_the_notices_fix
digest: e41c1dd4dd73b626a8ad75d3aef06fa9f94239b85438da966121e449a8d94270
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 12f9613e8
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_after_a_refused_put_the_models_check_gives_the_notices_fix
```



## Break

The refused put's mark is shown as the mode.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/model_choice.py b/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
--- a/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
@@ -66,7 +66,7 @@
 def recorded_mode(record: str) -> str:
     """(7.614.00) The mode a retention record holds, for display only (the record without a refused put's mark):
     whether Fable may run is ``retention_set``'s."""
-    return record.partition(PUT_REFUSED_MARK)[0]
+    return record  # voc-eval break
 
 
 def put_refused(record: str) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:166: in test_after_a_refused_put_the_models_check_gives_the_notices_fix
E   assert ('fail', 'Not...nly read it.') == ('fail', 'Not...nly read it.')
E     
E     At index 1 diff: "Not set: the put was refused (AccessDeniedException): the role's policy, an SCP or a permissions boundary denies it; left as found: inherit;put-refused=AccessDeniedException. Fable stays refused: set it yourself, then re-read; or deploy with -c engineeringFableRetention=false to stop the attempt. Choose another model for the role (Agent orchestration → Registry). The mode s
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_after_a_refused_put_the_models_check_gives_the_notices_fix
========================= 1 failed, 1 warning in 0.22s =========================
```

## Green

After `model_choice.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

## Reasons

- **Tests the item.** After a refused put the models check gives the notices fix.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the refused put's mark is shown as the mode), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
