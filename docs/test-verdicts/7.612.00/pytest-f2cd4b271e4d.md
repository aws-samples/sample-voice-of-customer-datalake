---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_an_unwired_store_reads_no_pass_as_recorded
digest: ec849f17aa4a86cc2bb6d02b85aa971978b3e92d4a9847e5c90ebe10932fdefd
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: ab314f681
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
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
E    +  where True = <function Store.<lambda> at 0xea47cf5a4930>('ws_01M98602E47SBH5HYT2TQGZP8M', 'migration-m3-run1')
E    +    where <function Store.<lambda> at 0xea47cf5a4930> = Store(frozen=<function Store.<lambda> at 0xea47cf5a40f0>, retention=<function Store.<lambda> at 0xea47cf5a41a0>, defau...d0>, record_run=<function Store.<lambda> at 0xea47cf5a4880>, pass_recorded=<function Store.<lambda> at 0xea47cf5a4930>).pass_recorded
E    +      where Store(frozen=<function Store.<lambda> at 0xea47cf5a40f0>, retention=<function Store.<lambda> at 0xea47cf5a41a0>, defau...d0>, record_run=<function Store.<lambda> at 0xea47cf5a4880>, pass_recorded=<function Store.<lambda> at 0xea47cf5a4930>) = <class 'erase_gone_copies.Store'>()
E    +        where <class 'erase_gone_copies.Store'> = <module 'erase_gone_copies' from 'voc-datalake/scripts/workspaces/erase_gone_copies.py'>.Store
FAILED voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_an_unwired_store_reads_no_pass_as_recorded
========================= 1 failed, 1 warning in 1.11s =========================
```

## Green

After `erase_gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 1.06s =========================
```

## Reasons

- **Tests the item.** An unwired store reads no pass as recorded.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (an unwired store reads every pass as recorded), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's four (978e1194f, a41700395, e051a5445, f9beec714) at ab314f681. The break is the one this test was pre-judged on (GO), placed in today's file.
