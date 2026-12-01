---
item: 7.209.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_end_after_the_approval_draft_drafts_no_second_version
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_end_after_the_approval_draft_drafts_no_second_version
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 07e17749b, the carry's base.

## Break

The run's `TENETSRUN#` row is not written with a draft (the once-per-run claim skipped).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/tenets.py b/voc-datalake/lambda/engineering/knowledge/tenets.py
--- a/voc-datalake/lambda/engineering/knowledge/tenets.py
+++ b/voc-datalake/lambda/engineering/knowledge/tenets.py
@@ -265,7 +265,7 @@
                              'version': {'N': str(version)}, 'event': {'S': 'drafted'}, 'by': {'S': author.id},
                              'at': {'S': at}, 'run_id': {'S': run_id}}, self.table),
             ]
-            if run_id:
+            if False:
                 items.append(create_only({**repo_key(ws, connection, f'{RUN_PREFIX}{run_id}'),
                                           'version': {'N': str(version)}, 'at': {'S': at}}, self.table))
             _held_to_the_grant(items)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py:70: in test_the_end_after_the_approval_draft_drafts_no_second_version
E   AssertionError: assert 'drafted' == 'kept'
E     
E     - kept
E     + drafted
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py::test_the_end_after_the_approval_draft_drafts_no_second_version
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `tenets.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_tenets_at_approval.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The run's later end, after the approval draft, drafts no second version.
- **Real path.** The real `draft_tenets` over the suite's moto engineering table and a fake workspace bucket, the store edges.
- **Not a tautology.** The expected outcomes and versions are literals of the test and the module's constants, not values a break computes.
- **Fails on the break.** With no claim, the end drafts version 2 (line 70).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/110 on voc-lead's carry of 7.174.00 as 7.209.00 (tree f249cff3, at 07e17749b): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/110 on tree 0ef22bd8 (the shared run_waiting.mark_waiting helper, for jscpd, moved this test's digest; no assertion changed): the same behaviour break; the Break, Red and Green above are this run's.
