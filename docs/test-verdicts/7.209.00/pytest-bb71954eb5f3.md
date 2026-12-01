---
item: 7.209.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_a_run_waiting_at_a_point_that_is_not_its_flows_is_not_drafted[coordinator]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_a_run_waiting_at_a_point_that_is_not_its_flows_is_not_drafted[coordinator]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 07e17749b, the carry's base.

## Break

`waiting_meta` counts any decision point, not only the flow's (`flow:<step>`).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/understand_end.py b/voc-datalake/lambda/engineering/runtime/understand_end.py
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -195,7 +195,7 @@
     meta = get_row(client, table, {'pk': {'S': run_pk(WORKSPACE, run_id)}, 'sk': {'S': 'META'}})
     if meta is None or string_attr(meta, 'status') != 'needs_human':
         return None
-    return meta if flow_step(string_attr(meta, 'needs_human')) else None
+    return meta
 
 
 def _draft(run_id: str, *, client: Any, table: str, workspace: Any, store: PackStore,
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py:87: in test_a_run_waiting_at_a_point_that_is_not_its_flows_is_not_drafted
E   AssertionError: assert 'drafted' == 'not_ended'
E     
E     - not_ended
E     + drafted
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_a_run_waiting_at_a_point_that_is_not_its_flows_is_not_drafted[coordinator]
========================= 1 failed, 1 warning in 0.32s =========================
```

## Green

After `understand_end.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py . [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py . [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A run waiting at a point that is not its flow's (the coordinator's) is not drafted.
- **Real path.** The real `draft_tenets` over the suite's moto engineering table and a fake workspace bucket, the store edges.
- **Not a tautology.** The expected outcomes and versions are literals of the test and the module's constants, not values a break computes.
- **Fails on the break.** With any point counted, it is drafted.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/110 on voc-lead's carry of 7.174.00 as 7.209.00 (tree f249cff3, at 07e17749b): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/110 on tree 0ef22bd8 (the shared run_waiting.mark_waiting helper, for jscpd, moved this test's digest; no assertion changed): the same behaviour break; the Break, Red and Green above are this run's.
