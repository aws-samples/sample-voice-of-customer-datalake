---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_row_that_is_no_completed_whole_source_erasure_of_the_deployment_before_the_copy_covers_nothing[after_the_copy]
digest: ed8e35c1a3af3ecfb349a23bc359bfc6248554d618edf126827ede30b2c6fc38
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1 (12-15: "go with your recommendations"), release (i): the erasure path deletes default's copy of a source erased after M2, each delete logged with its tombstone, never by th…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_row_that_is_no_completed_whole_source_erasure_of_the_deployment_before_the_copy_covers_nothing[after_the_copy]'
```



## Break

_records stops before the checkpoint's last page.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -204,7 +204,7 @@
     checkpoint = CHECKPOINT_SK.format(family=family, delta=delta)
     pages = _stored((_read(workspaces, ws, checkpoint) or {}).get('pages'))
     page, part = start
-    while page <= pages:
+    while page < pages:  # voc-eval break
         head = _read(workspaces, ws, f'{checkpoint}{GONE_MARK}{page:06}#000')
         parts = _stored((head or {}).get('parts'))
         if head is None:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:624: in test_a_run_row_that_is_no_completed_whole_source_erasure_of_the_deployment_before_the_copy_covers_nothing
E   AssertionError: assert (0, {'gone_not_erased': 0}) == (0, {'gone_not_erased': 1})
E     
E     At index 1 diff: {'gone_not_erased': 0} != {'gone_not_erased': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_run_row_that_is_no_completed_whole_source_erasure_of_the_deployment_before_the_copy_covers_nothing[after_the_copy]
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

## Reasons

- **Tests the item.** A run row that is no completed whole source erasure of the deployment before the copy covers nothing.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (_records stops before the checkpoint's last page), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
