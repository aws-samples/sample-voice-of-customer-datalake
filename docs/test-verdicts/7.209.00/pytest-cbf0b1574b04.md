---
item: 7.209.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_packs_are_drafted_when_the_tenets_draft_fails
digest: 3a328b4e1ef726519f6e32ee39b36f690e0be69cf17f6f00710b58e6bd951170
verdict: ACCEPT
evaluator: voc-eval/110
author: voc-mp-b/author
sha: 07e17749b
tree: 0ef22bd8a067488bd227e04a3a92e576dcdca465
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_packs_are_drafted_when_the_tenets_draft_fails
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 07e17749b, the carry's base.

## Break

A failed tenets draft stops the action before the packs (answered `failed`).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/handler.py b/voc-datalake/lambda/engineering/runtime/handler.py
--- a/voc-datalake/lambda/engineering/runtime/handler.py
+++ b/voc-datalake/lambda/engineering/runtime/handler.py
@@ -1392,7 +1392,8 @@
         # (a blocked step's notes may be partial, and the draft is once per run: never drafted from one)
         logger.info('engineering pack: the run is not at its approval step', extra={'run_id': run_id})
         return {'run_id': run_id, 'outcome': 'not_at_approval'}
-    draft_tenets_at_end(run_id, at_approval=True)   # (never raises; what came of it is logged)
+    if draft_tenets_at_end(run_id, at_approval=True) == 'failed':
+        return {'run_id': run_id, 'outcome': 'failed'}
     drafts = draft_pack_at_end(run_id, remaining_ms=_remaining_ms, at_approval=True)
     return {'run_id': run_id, 'outcome': drafts.outcome}
 
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py:150: in test_the_packs_are_drafted_when_the_tenets_draft_fails
E   AssertionError: assert {'run_id': '0...me': 'failed'} == {'run_id': '0...e': 'drafted'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'outcome': 'failed'} != {'outcome': 'drafted'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_packs_are_drafted_when_the_tenets_draft_fails
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py . [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py . [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py . [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The packs are drafted even when the tenets' draft fails.
- **Real path.** The real runtime `draft_pack_action` over the suite's moto table and bucket, the approval-step check patched to say where the run waits.
- **Not a tautology.** The expected outcomes and versions are literals of the test and the module's constants, not values a break computes.
- **Fails on the break.** With the action stopped, it answers `failed`, not `drafted` (line 150).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/110 on voc-lead's carry of 7.174.00 as 7.209.00 (tree f249cff3, at 07e17749b): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/110 on tree 0ef22bd8 (the shared run_waiting.mark_waiting helper, for jscpd, moved this test's digest; no assertion changed): the same behaviour break; the Break, Red and Green above are this run's.
