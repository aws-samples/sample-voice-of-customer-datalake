---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_fallback_is_on_the_status_report_as_retention_mode
digest: 8599f02b1fac23bf65c2825adc8e424532bedbb1cfb17f8d01e60d648af0da2e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_fallback_is_on_the_status_report_as_retention_mode
```



## Break

The status report's fallback always says refusal.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/status.py b/voc-datalake/lambda/engineering/runtime/harness/status.py
--- a/voc-datalake/lambda/engineering/runtime/harness/status.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/status.py
@@ -43,7 +43,7 @@
     def fell_back(self, declined: str, to: str, why: str, turn: int) -> None:
         """(7.616.00) The session's model ``declined`` at ``turn`` and the session went on with ``to`` from there
         (``why``: ``refusal`` or ``retention_mode``), reported at once so the run page can say so."""
-        self.model_fallback = {'from': declined, 'to': to, 'why': why, 'turn': turn}
+        self.model_fallback = {'from': declined, 'to': to, 'why': 'refusal', 'turn': turn}  # voc-eval break
         self.write()
 
     def tool(self, name: str) -> None:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:292: in test_a_retention_fallback_is_on_the_status_report_as_retention_mode
E   AssertionError: assert {'from': 'glo...l', 'turn': 0} == {'from': 'glo...e', 'turn': 0}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'why': 'refusal'} != {'why': 'retention_mode'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_fallback_is_on_the_status_report_as_retention_mode
========================= 1 failed, 1 warning in 0.20s =========================
```

## Green

After `status.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

## Reasons

- **Tests the item.** A retention fallback is on the status report as retention mode.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the status report's fallback always says refusal), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
