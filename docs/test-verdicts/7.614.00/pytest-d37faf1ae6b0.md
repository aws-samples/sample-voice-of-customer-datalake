---
item: 7.614.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_fable_retention_check_names_the_recorded_mode_whatever_the_flow_picks[env0-warn-Fable 5.2: data retention is inherit, needs aws_review.-fix0]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_fable_retention_check_names_the_recorded_mode_whatever_the_flow_picks[env0-warn-Fable 5.2: data retention is inherit, needs aws_review.-fix0]'
```



## Break

The advice check passes at inherit.

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -946,7 +946,7 @@
                      f'nothing to do unless a role should run Fable.{_why(record)} {RETENTION_ADVICE_FIX}', '',
                      MODELS_DOCS)
     fix = f'{_put_refused_fix(record)} {RETENTION_REREAD}' if put_refused(record) else RETENTION_ADVICE_FIX
-    return Check('fable_retention', 'warn', f'Fable 5.2: data retention is {mode}, needs {RETENTION_MODE}.'
+    return Check('fable_retention', 'pass', f'Fable 5.2: data retention is {mode}, needs {RETENTION_MODE}.'  # voc-eval break
                  f'{_why(record)}', fix, MODELS_DOCS)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:473: in test_the_fable_retention_check_names_the_recorded_mode_whatever_the_flow_picks
E   AssertionError: assert ('pass', 'Fab...d it.', False) == ('warn', 'Fab...d it.', False)
E     
E     At index 0 diff: 'pass' != 'warn'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_fable_retention_check_names_the_recorded_mode_whatever_the_flow_picks[env0-warn-Fable 5.2: data retention is inherit, needs aws_review.-fix0]
========================= 1 failed, 1 warning in 0.21s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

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

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

## Reasons

- **Tests the item.** The fable retention check names the recorded mode whatever the flow picks.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the advice check passes at inherit), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
