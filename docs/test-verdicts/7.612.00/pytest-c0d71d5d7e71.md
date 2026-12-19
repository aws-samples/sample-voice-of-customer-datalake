---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_a_dry_run_counts_and_writes_nothing
digest: 08365c5fbcec9c64de0acd0502ccd1c8e9d7fa55a3cee75982178931cbd0dd4f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_a_dry_run_counts_and_writes_nothing
```



## Break

The count is asked for one record more than --max-pages.

```diff
diff --git a/voc-datalake/scripts/workspaces/erase_gone_copies.py b/voc-datalake/scripts/workspaces/erase_gone_copies.py
--- a/voc-datalake/scripts/workspaces/erase_gone_copies.py
+++ b/voc-datalake/scripts/workspaces/erase_gone_copies.py
@@ -161,7 +161,7 @@
         if not isinstance(found, str):
             return report(m1.REFUSED, delta=delta, **found)
         ws = found
-        counts = store.counted(ws, delta, max_pages)
+        counts = store.counted(ws, delta, max_pages + 1)  # voc-eval break
         shown = {'workspace_id': ws, 'delta': delta, 'families': counts['families'], 'more': counts['more']}
         if not apply:
             return report(m1.READY, outcome=WOULD_ERASE, **shown)
```

## Red

```
___________________ test_a_dry_run_counts_and_writes_nothing ___________________
<scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py:108: in test_a_dry_run_counts_and_writes_nothing
    assert (world.counted_with, world.writes) == ([(WS, DELTA, 7)], [])
E   AssertionError: assert ([('ws_01M986...un1', 8)], []) == ([('ws_01M986...un1', 7)], [])
E     
E     At index 0 diff: [('ws_01M98602E47SBH5HYT2TQGZP8M', 'migration-m3-run1', 8)] != [('ws_01M98602E47SBH5HYT2TQGZP8M', 'migration-m3-run1', 7)]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_a_dry_run_counts_and_writes_nothing
============================== 1 failed in 1.62s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_a_dry_run_counts_and_writes_nothing
============================== 1 passed in 1.62s ===============================
```

```
============================== 1 passed in 1.78s ===============================
```

```
============================== 1 passed in 1.60s ===============================
```

## Reasons

- **Tests the item.** A dry run counts and writes nothing.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the count is asked for one record more than --max-pages), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
