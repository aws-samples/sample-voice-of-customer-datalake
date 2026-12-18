---
item: 7.614.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_runs_start_refuses_a_native_fable_by_name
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_runs_start_refuses_a_native_fable_by_name
```



## Break

The launch's refusal does not name the recorded mode.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/handler.py b/voc-datalake/lambda/engineering/runtime/handler.py
--- a/voc-datalake/lambda/engineering/runtime/handler.py
+++ b/voc-datalake/lambda/engineering/runtime/handler.py
@@ -1014,7 +1014,7 @@
         chosen = model_choice.chosen(choice, roles.get(role, ''))
         model = model_choice.bedrock_model(chosen, '')
         if model and model not in enabled:
-            raise RuntimeRefused(f'the {role} runs on the native harness: {harness_switch.refusal(model, os.environ)}')
+            raise RuntimeRefused(f'the {role} runs on the native harness: {model_choice.not_enabled(model)}')  # voc-eval break
 
 
 def _goal(event: Mapping[str, Any]) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:197: in test_a_runs_start_refuses_a_native_fable_by_name
E   AssertionError: assert 'the builder ...only read it.' == 'the builder ...only read it.'
E     
E     Skipping 218 identical leading characters in diff, use -v to show
E     Skipping 325 identical trailing characters in diff, use -v to show
E     - corded as inherit at the l
E     ?           ^ ^^^^^
E     + corded as unknown at the l
E     ?           ^ ^^^^^
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_runs_start_refuses_a_native_fable_by_name
========================= 1 failed, 1 warning in 0.24s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.19s =========================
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

- **Tests the item.** A runs start refuses a native fable by name.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the launch's refusal does not name the recorded mode), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
