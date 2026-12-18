---
item: 7.614.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_refusal_from_bedrock_is_recorded_as_changed_since_then_opus[ValidationException-This model requires the account data retention mode aws_review; the mode is inherit.]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_refusal_from_bedrock_is_recorded_as_changed_since_then_opus[ValidationException-This model requires the account data retention mode aws_review; the mode is inherit.]'
```



## Break

A retention fallback tells the model it declined.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
--- a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
@@ -267,7 +267,7 @@
         if session.context.transcript is not None:
             session.context.transcript.record('model_fallback', model=declined, to=self._model_id, turn=turn, **why)
         # (7.614.00) a retention refusal: the model is told only that it goes on (the record keeps the whole text)
-        reason = ('cannot run in this account here' if why.get('why') == 'retention_mode'
+        reason = ('cannot run in this account here' if False  # voc-eval break
                   else 'declined to go on with this task')
         said = (f'{declined} {reason}, so you continue it on {self._model_id} in a new '
                 'conversation. Check what is already done before you repeat a step.')
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:305: in test_a_retention_refusal_from_bedrock_is_recorded_as_changed_since_then_opus
E   AssertionError: assert 'global.anthropic.claude-fable-5-2 cannot run in this account here, so you continue it on global.anthropic.claude-opus-5-5' in 'Task task-1: Fix the failing parser test\n\nMake tests/test_parse.py pass.\n\n<<<DATA knowledge:1 c3bf1a8c3284d8fa>>>...\nYour notes and plan:\n<<<DATA checkpoint c3bf1a8c3284d8fa>>>\n\nplan: []\n<<<END DATA checkpoint c3bf1a8c3284d8fa>>>'
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_refusal_from_bedrock_is_recorded_as_changed_since_then_opus[ValidationException-This model requires the account data retention mode aws_review; the mode is inherit.]
========================= 1 failed, 1 warning in 0.22s =========================
```

## Green

After `converse_loop.py` was copied back and compared byte-identical:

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

- **Tests the item.** A retention refusal from bedrock is recorded as changed since then opus.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a retention fallback tells the model it declined), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
