---
item: 7.614.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_refusal_from_bedrock_is_recorded_as_changed_since_then_opus[ValidationException-This model requires the account data retention mode aws_review; the mode is inherit.]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_refusal_from_bedrock_is_recorded_as_changed_since_then_opus[ValidationException-This model requires the account data retention mode aws_review; the mode is inherit.]'
```



## Break

A retention fallback tells the model it declined.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
--- a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
@@ -277,7 +277,7 @@
         # (7.616.00) and on the status report, which the supervisor keeps on the session row for the run page
         session.context.status.fell_back(declined, self._model_id, why['why'], turn)
         # (7.614.00) a retention refusal: the model is told only that it goes on (the record keeps the whole text)
-        reason = ('cannot run in this account here' if why.get('why') == FALLBACK_RETENTION
+        reason = ('cannot run in this account here' if False  # voc-eval break
                   else 'declined to go on with this task')
         said = (f'{declined} {reason}, so you continue it on {self._model_id} in a new '
                 'conversation. Check what is already done before you repeat a step.')
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:285: in test_a_retention_refusal_from_bedrock_is_recorded_as_changed_since_then_opus
E   AssertionError: assert 'global.anthropic.claude-fable-5-2 cannot run in this account here, so you continue it on global.anthropic.claude-opus-5-5' in 'Task task-1: Fix the failing parser test\n\nMake tests/test_parse.py pass.\n\n<<<DATA knowledge:1 43740346e0e9a921>>>...\nYour notes and plan:\n<<<DATA checkpoint 43740346e0e9a921>>>\n\nplan: []\n<<<END DATA checkpoint 43740346e0e9a921>>>'
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_refusal_from_bedrock_is_recorded_as_changed_since_then_opus[ValidationException-This model requires the account data retention mode aws_review; the mode is inherit.]
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `converse_loop.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

## Reasons

- **Tests the item.** A retention refusal from bedrock is recorded as changed since then opus.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a retention fallback tells the model it declined), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149 with 7.616.00 in the tree): the train moved this test's digest, and its earlier Break no longer places in today's file (the why is model_choice's FALLBACK_RETENTION now). The Break is the same rule written against today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
