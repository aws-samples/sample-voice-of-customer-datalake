---
item: 7.209.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_an_ended_run_asked_at_approval_takes_the_ended_path
digest: 101d0451a70089b034b4e689aa9a115254c6984a77b7085d1913a78852ee3658
verdict: ACCEPT
evaluator: voc-eval/121
author: voc-mp-b/author
sha: 67141373a
tree: e02d94eddff464e512deaa74b05228e84aa02d39
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An Understand run's recorded tenets are drafted at its approval step, beside its packs (the runtime's `draft_pack` action, `at_approval`), so its approver has tenets to accept: a run waiting at its flow's decision point counts, an active run or one waiting at another point does not, an ended run still takes the ended path, and once per run (its `TENETSRUN#` row), so the later end drafts nothing more. A Tenets flow with no approval step drafts at its end as before, and a failed tenets draft never stops the packs'.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_an_ended_run_asked_at_approval_takes_the_ended_path
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

Asked `at_approval`, the ended path is skipped (only a waiting run is read).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/tenets_end.py b/voc-datalake/lambda/engineering/runtime/tenets_end.py
--- a/voc-datalake/lambda/engineering/runtime/tenets_end.py
+++ b/voc-datalake/lambda/engineering/runtime/tenets_end.py
@@ -85,7 +85,7 @@
 def _draft(run_id: str, *, client: Any, table: str, workspace: Any, store: Any, at_approval: bool = False) -> str:
     from engineering.knowledge.store import Actor, PackError
 
-    meta = ended_meta(client, table, run_id)
+    meta = None if at_approval else ended_meta(client, table, run_id)
     if meta is None and at_approval:
         # (here, not at the top: the end's own path never needs the packs' module)
         from engineering.runtime.understand_end import waiting_meta
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py:100: in test_an_ended_run_asked_at_approval_takes_the_ended_path
E   AssertionError: assert 'not_ended' == 'drafted'
E     
E     - drafted
E     + not_ended
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_an_ended_run_asked_at_approval_takes_the_ended_path
========================= 1 failed, 1 warning in 0.29s =========================
```

## Green

After `tenets_end.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An ended run asked at approval still takes the ended path and is drafted.
- **Real path.** The real `draft_tenets` over the suite's moto engineering table and a fake workspace bucket, the store edges.
- **Not a tautology.** The expected outcomes and versions are literals of the test and the module's constants, not values a break computes.
- **Fails on the break.** With the ended path skipped, it is not drafted (line 100).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/110 on voc-lead's carry of 7.174.00 as 7.209.00 (tree f249cff3, at 07e17749b): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/110 on tree 0ef22bd8 (the shared run_waiting.mark_waiting helper, for jscpd, moved this test's digest; no assertion changed): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
