---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_the_named_parameter_is_read_and_its_value_is_the_record
digest: 48faa8b227f98c358c05fd025fe14198a0c66828c6ea0aa79f32b1df3904d830
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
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

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_the_named_parameter_is_read_and_its_value_is_the_record
```



## Break

The parameter's value is not the record as written (it is upper-cased).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/retention_record.py b/voc-datalake/lambda/engineering/runtime/harness/retention_record.py
--- a/voc-datalake/lambda/engineering/runtime/harness/retention_record.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/retention_record.py
@@ -66,7 +66,7 @@
     """GetParameter's ``Parameter.Value`` when it is a string, else None (an answer off its shape)."""
     parameter = answer.get('Parameter') if isinstance(answer, Mapping) else None
     value = parameter.get('Value') if isinstance(parameter, Mapping) else None
-    return value if isinstance(value, str) else None
+    return value.upper() if isinstance(value, str) else None  # voc-eval break
 
 
 def _code(error: Exception) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py F  [100%]
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py:77: in test_the_named_parameter_is_read_and_its_value_is_the_record
E   AssertionError: assert 'INHERIT' == 'inherit'
E     
E     - inherit
E     + INHERIT
FAILED voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_the_named_parameter_is_read_and_its_value_is_the_record
========================= 1 failed, 1 warning in 0.17s =========================
```

## Green

After `retention_record.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

## Reasons

- **Tests the item.** The named parameter is read and its value is the record.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the parameter's value is not the record as written (it is upper-cased)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
