---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_the_default_log_is_this_modules_logger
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_the_default_log_is_this_modules_logger
```



## Break

A failed read is '' (no role runs Fable), not the unreadable record.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/retention_record.py b/voc-datalake/lambda/engineering/runtime/harness/retention_record.py
--- a/voc-datalake/lambda/engineering/runtime/harness/retention_record.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/retention_record.py
@@ -126,7 +126,7 @@
             return kept[1]
         self._log.warning('engineering: the Fable retention record %s could not be read (%s): Fable is refused, read '
                           'again in %.0f s', name, code, self._window)
-        return unreadable(code)
+        return ''  # voc-eval break
 
     def env_with_record(self, env: Mapping[str, str]) -> dict[str, str]:
         """A copy of ``env`` with ``ENGINEERING_FABLE_RETENTION`` the record (``record``): the one env a request passes
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py F  [100%]
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py:270: in test_the_default_log_is_this_modules_logger
E   AssertionError: assert '' == 'unreadable;c...meterNotFound'
E     
E     - unreadable;code=ParameterNotFound
FAILED voc-datalake/lambda/engineering/runtime/test/test_retention_record.py::test_the_default_log_is_this_modules_logger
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
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_retention_record.py .  [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

## Reasons

- **Tests the item.** The default log is this modules logger.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a failed read is '' (no role runs Fable), not the unreadable record), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
