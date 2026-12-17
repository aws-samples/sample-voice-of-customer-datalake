---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_a_pass_m3_never_recorded_is_refused_by_name_before_the_count[apply]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_a_pass_m3_never_recorded_is_refused_by_name_before_the_count[apply]'
```



## Break

Erase-gone-copies no longer refuses a pass no M3 run recorded.

```diff
diff --git a/voc-datalake/scripts/workspaces/erase_gone_copies.py b/voc-datalake/scripts/workspaces/erase_gone_copies.py
--- a/voc-datalake/scripts/workspaces/erase_gone_copies.py
+++ b/voc-datalake/scripts/workspaces/erase_gone_copies.py
@@ -133,7 +133,7 @@
               else None if status == 'migrating' else DEFAULT_NOT_MIGRATING)
     if reason is not None or ws is None:
         return {'reason': reason or NO_DEFAULT}
-    return ws if store.pass_recorded(ws, delta) else {'reason': DELTA_NOT_RECORDED, 'workspace_id': ws}
+    return ws  # voc-eval break
 
 
 def job_row(ws: str, job_id: str, *, delta: str, legal_basis: str, operator: str, at: str) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py F       [100%]
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py:327: in test_a_pass_m3_never_recorded_is_refused_by_name_before_the_count
E   AssertionError: assert ('ready', Non...tion-m3-run1') == ('refused', '...tion-m3-run1')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_a_pass_m3_never_recorded_is_refused_by_name_before_the_count[apply]
========================= 1 failed, 1 warning in 1.39s =========================
```

## Green

After `erase_gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 1.24s =========================
```

## Reasons

- **Tests the item.** A pass m3 never recorded is refused by name before the count.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (erase-gone-copies no longer refuses a pass no M3 run recorded), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's four (978e1194f, a41700395, e051a5445, f9beec714) at ab314f681. The break is the one this test was pre-judged on (GO), placed in today's file.
