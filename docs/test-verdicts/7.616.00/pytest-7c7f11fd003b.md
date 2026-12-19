---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_each_failure_with_no_value_read_before_is_the_unreadable_record_never_raised[not-found]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_each_failure_with_no_value_read_before_is_the_unreadable_record_never_raised[not-found]'
```



## Break

An unreadable record's mode is its mark, not unknown.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/model_choice.py b/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
--- a/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
@@ -90,8 +90,6 @@
     """(7.614.00) The mode a retention record holds, for display only (the record without a refused put's mark):
     whether Fable may run is ``retention_set``'s. (7.616.00) An unreadable record (``UNREADABLE_MARK``) shows as
     ``unknown``: no mode was read."""
-    if record.startswith(UNREADABLE_MARK):
-        return 'unknown'
     return record.partition(PUT_REFUSED_MARK)[0]
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py F  [100%]
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py:140: in test_each_failure_with_no_value_read_before_is_the_unreadable_record_never_raised
E   AssertionError: assert (False, 'unre...eterNotFound') == (False, 'unkn...eterNotFound')
E     
E     At index 1 diff: 'unreadable;code=ParameterNotFound' != 'unknown'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_each_failure_with_no_value_read_before_is_the_unreadable_record_never_raised[not-found]
========================= 1 failed, 1 warning in 0.18s =========================
```

## Green

After `model_choice.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

## Reasons

- **Tests the item.** Each failure with no value read before is the unreadable record never raised.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (an unreadable record's mode is its mark, not unknown), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
