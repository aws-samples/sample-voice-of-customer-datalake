---
item: 7.356.01
test: voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py::test_the_fields_a_copy_never_inherits
digest: 3d7edb5522435eed3c434467c8bb6f3668f3c38371f9294ba0fc9b3ea609235e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 3b39a4b4d
tree: c1c861af27da2cf37a4eabade4265546e1938c0c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two mutation tests brought to 7.314.00 and 7.315.00 (tests only; no behaviour change).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py::test_the_fields_a_copy_never_inherits
```

## Break

A copy inherits its source's pin form id: `PIN_FORM_FIELD` removed from `_DUPLICATE_DROPPED_FIELDS` in `api/projects.py`. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -3911,7 +3911,6 @@
     'created_at', 'updated_at', 'job_id',
     # A workspace version's own pin form id: a copy's row names none, as a deployment copy's never did, so its readers
     # fall back to the deployment's ``pin_form_id`` of the copy's id.
-    PIN_FORM_FIELD,
 })
 _MANAGED_DUPLICATE_TYPES = {'PRD#': 'prd', 'PRFAQ#': 'prfaq', 'PROTOTYPE#': 'prototype'}
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py F       [100%]
voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py:1771: in test_the_fields_a_copy_never_inherits
E   AssertionError: assert ['base_title'...'job_id', ...] == ['base_title'...'job_id', ...]
E     
E     At index 6 diff: 'pk' != 'pin_form_id'
E     Right contains one more item: 'version_allocation_id'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py::test_the_fields_a_copy_never_inherits
========================= 1 failed, 1 warning in 0.81s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py .       [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py .       [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py .       [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

## Reasons

What it asserts: test the fields a copy never inherits. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a copy inherits its source's pin form id: `PIN_FORM_FIELD` removed from `_DUPLICATE_DROPPED_FIELDS` in `api/projects.py`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval3: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.620.00 (at f4e0c9ce3, tree b8f070d4): train 7.620.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 3b39a4b4d, tree c1c861af): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
