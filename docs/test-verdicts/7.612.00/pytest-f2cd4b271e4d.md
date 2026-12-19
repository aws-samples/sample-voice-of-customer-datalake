---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_an_unwired_store_reads_no_pass_as_recorded
digest: 08365c5fbcec9c64de0acd0502ccd1c8e9d7fa55a3cee75982178931cbd0dd4f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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

3h-M3, the owner's item 1, release (ii): the operator's command that starts 7.611.00's erase_gone_copies, its docs and M3's runbook step.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_an_unwired_store_reads_no_pass_as_recorded
```



## Break

An unwired store reads every pass as recorded.

```diff
diff --git a/voc-datalake/scripts/workspaces/erase_gone_copies.py b/voc-datalake/scripts/workspaces/erase_gone_copies.py
--- a/voc-datalake/scripts/workspaces/erase_gone_copies.py
+++ b/voc-datalake/scripts/workspaces/erase_gone_copies.py
@@ -112,7 +112,7 @@
     record_run: Callable[[str, Mapping[str, Any]], bool] = lambda _holder, _report: True
     #: Whether M3 recorded the pass (``pass_recorded``: its checkpoint of any family in default's
     #: partition). Unwired reads no pass as recorded, so the command refuses ``delta_not_recorded``.
-    pass_recorded: Callable[[str, str], bool] = lambda _ws, _delta: False
+    pass_recorded: Callable[[str, str], bool] = lambda _ws, _delta: True  # voc-eval break
 
 
 def runs_the_mode(version: str | None) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py F       [100%]
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py:334: in test_an_unwired_store_reads_no_pass_as_recorded
E   AssertionError: assert True is False
E    +  where True = <function Store.<lambda> at 0xfc0991d594e0>('ws_01M98602E47SBH5HYT2TQGZP8M', 'migration-m3-run1')
E    +    where <function Store.<lambda> at 0xfc0991d594e0> = Store(frozen=<function Store.<lambda> at 0xfc0991d58ca0>, retention=<function Store.<lambda> at 0xfc0991d58d50>, defau...80>, record_run=<function Store.<lambda> at 0xfc0991d59430>, pass_recorded=<function Store.<lambda> at 0xfc0991d594e0>).pass_recorded
E    +      where Store(frozen=<function Store.<lambda> at 0xfc0991d58ca0>, retention=<function Store.<lambda> at 0xfc0991d58d50>, defau...80>, record_run=<function Store.<lambda> at 0xfc0991d59430>, pass_recorded=<function Store.<lambda> at 0xfc0991d594e0>) = <class 'erase_gone_copies.Store'>()
E    +        where <class 'erase_gone_copies.Store'> = <module 'erase_gone_copies' from 'voc-datalake/scripts/workspaces/erase_gone_copies.py'>.Store
FAILED voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_an_unwired_store_reads_no_pass_as_recorded
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `erase_gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

## Reasons

- **Tests the item.** An unwired store reads no pass as recorded.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (an unwired store reads every pass as recorded), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's four (978e1194f, a41700395, e051a5445, f9beec714) at ab314f681. The break is the one this test was pre-judged on (GO), placed in today's file.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
