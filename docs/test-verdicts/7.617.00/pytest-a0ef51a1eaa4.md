---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_requested_days.py::test_a_whole_number_is_bounded_and_absent_is_the_default[an-int]
digest: 832b993b57e9ae94e5b617de26b491c0d26c79372b47a2591f8ac4eec58cd8c4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_requested_days.py::test_a_whole_number_is_bounded_and_absent_is_the_default[an-int]'
```



## Break

A whole number is read as the default.

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -141,7 +141,7 @@
     if isinstance(value, float) and value.is_integer():
         return validate_days(int(value), default=default)
     if isinstance(value, int | str) and _whole_number(value):
-        return validate_days(value, default=default)
+        return default  # voc-eval break
     raise ValidationError(DAYS_NOT_A_NUMBER_MESSAGE)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_requested_days.py F                 [100%]
voc-datalake/lambda/shared/test/test_requested_days.py:16: in test_a_whole_number_is_bounded_and_absent_is_the_default
E   assert 30 == 45
E    +  where 30 = validate_requested_days(45, default=30)
FAILED voc-datalake/lambda/shared/test/test_requested_days.py::test_a_whole_number_is_bounded_and_absent_is_the_default[an-int]
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_requested_days.py .                 [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_requested_days.py .                 [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_requested_days.py .                 [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

## Reasons

- **Tests the item.** A whole number is bounded and absent is the default.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a whole number is read as the default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's follow-ups, 12-19 21:13) at 243444ff4 with 7.617.00's tree.
