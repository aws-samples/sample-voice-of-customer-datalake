---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_requested_days.py::test_a_bool_or_no_whole_number_is_a_400[true]
digest: cc69bc453dce35f9fbe83e0496343b4fb5d3ff75ec8c6e5c44e883a960954bc5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 0e0dec2a1
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_requested_days.py::test_a_bool_or_no_whole_number_is_a_400[true]'
```



## Break

A bool reads as a whole number.

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -138,8 +138,6 @@
 
 def _whole_number(value: int | str) -> bool:
     """Whether ``value`` reads as a window: an int of 0 to six digits (never a bool) or at most six ASCII digits."""
-    if isinstance(value, bool):
-        return False
     if isinstance(value, int):
         return 0 <= value <= _WINDOW_MAX
     return _WINDOW_DIGITS_RE.fullmatch(value.strip()) is not None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_requested_days.py F                 [100%]
voc-datalake/lambda/shared/test/test_requested_days.py:30: in test_a_bool_or_no_whole_number_is_a_400
E   Failed: DID NOT RAISE ValidationError
FAILED voc-datalake/lambda/shared/test/test_requested_days.py::test_a_bool_or_no_whole_number_is_a_400[true]
========================= 1 failed, 1 warning in 0.78s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_requested_days.py .                 [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_requested_days.py .                 [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_requested_days.py .                 [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

## Reasons

- **Tests the item.** A bool or no whole number is a 400.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a bool reads as a whole number), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's follow-ups, 12-19 21:13) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
