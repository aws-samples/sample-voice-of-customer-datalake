---
item: 7.614.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_under_the_eu_scope_with_the_held_models_unknown_fable_is_not_offered_never_the_retention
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_under_the_eu_scope_with_the_held_models_unknown_fable_is_not_offered_never_the_retention
```



## Break

Under eu a Fable role gets the retention's line.

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -866,7 +866,7 @@
     recorded): the line naming the mode; None when no such role, or the mode is set."""
     record = ctx.settings.fable_retention
     roles = sorted({role for model in models if _held(ctx.settings, model) for role in models[model]})
-    if not roles or retention_set(record) or ctx.settings.inference_scope == 'eu':
+    if not roles or retention_set(record):  # voc-eval break
         return None
     mode = recorded_mode(record) or 'unknown'
     return f'Fable 5.2: data retention is {mode}, needs {RETENTION_MODE} (for {", ".join(roles)}).{_why(record)}'
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:441: in test_under_the_eu_scope_with_the_held_models_unknown_fable_is_not_offered_never_the_retention
E   AssertionError: assert ('fail', 'Fab...nly read it.') == ('fail', 'The...→ Registry).')
E     
E     At index 1 diff: 'Fable 5.2: data retention is inherit, needs aws_review (for hunter).' != 'The hunter: Fable 5.2 is not offered under -c inferenceScope=eu: Amazon Bedrock has no eu. inference profile for it, so this deployment grants it to no role.'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_under_the_eu_scope_with_the_held_models_unknown_fable_is_not_offered_never_the_retention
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

- **Tests the item.** Under the eu scope with the held models unknown fable is not offered never the retention.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (under eu a Fable role gets the retention's line), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
