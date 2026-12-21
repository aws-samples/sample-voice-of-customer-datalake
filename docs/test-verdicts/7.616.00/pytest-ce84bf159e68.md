---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_fallback_is_on_the_status_report_as_retention_mode
digest: 3379986323bd28f728fad595b70e41ba4e5a91d2580c00748cb047c6174edb5d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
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
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:297: in test_a_retention_fallback_is_on_the_status_report_as_retention_mode
E   AssertionError: assert {'from': 'glo...l', 'turn': 0} == {'from': 'glo...e', 'turn': 0}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'why': 'refusal'} != {'why': 'retention_mode'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_fallback_is_on_the_status_report_as_retention_mode
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `status.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

## Reasons

- **Tests the item.** A retention fallback is on the status report as retention mode.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the status report's fallback always says refusal), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
