---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_a_missing_or_denied_parameter_refuses_fable_at_once_even_after_a_good_read[not-found]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_a_missing_or_denied_parameter_refuses_fable_at_once_even_after_a_good_read[not-found]'
```



## Break

A missing or denied parameter keeps the last value.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/retention_record.py b/voc-datalake/lambda/engineering/runtime/harness/retention_record.py
--- a/voc-datalake/lambda/engineering/runtime/harness/retention_record.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/retention_record.py
@@ -119,7 +119,7 @@
         once, if it was read recently; else, and always for a missing or denied parameter, the unreadable record. Any
         failure clears the kept value. Logged, once per window."""
         kept, self._kept = self._kept, None
-        if (code not in REFUSING_CODES and kept is not None and kept[0] == name
+        if (kept is not None and kept[0] == name  # voc-eval break
                 and now - kept[2] <= KEPT_AGE_WINDOWS * self._window):
             self._log.warning('engineering: the Fable retention record %s could not be read (%s): kept the last value '
                               'read, %s, for %.0f s more', name, code, kept[1], self._window)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py F  [100%]
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py:211: in test_a_missing_or_denied_parameter_refuses_fable_at_once_even_after_a_good_read
E   AssertionError: assert 'aws_review' == 'unreadable;c...meterNotFound'
E     
E     - unreadable;code=ParameterNotFound
E     + aws_review
FAILED voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_a_missing_or_denied_parameter_refuses_fable_at_once_even_after_a_good_read[not-found]
========================= 1 failed, 1 warning in 0.18s =========================
```

## Green

After `retention_record.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

## Reasons

- **Tests the item.** A missing or denied parameter refuses fable at once even after a good read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a missing or denied parameter keeps the last value), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
