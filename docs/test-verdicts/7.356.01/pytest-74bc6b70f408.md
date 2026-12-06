---
item: 7.356.01
test: voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py::test_the_fields_a_copy_never_inherits
digest: 187b66f3c663ac129030f49fc277fa303a204d83028f5c4bfc18bc26b16725cf
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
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
index 532f6d863..1786692d7 100644
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -3774,7 +3774,6 @@ _DUPLICATE_DROPPED_FIELDS = frozenset({
     'created_at', 'updated_at', 'job_id',
     # A workspace version's own pin form id: a copy's row names none, as a deployment copy's never did, so its readers
     # fall back to the deployment's ``pin_form_id`` of the copy's id.
-    PIN_FORM_FIELD,
 })
 _MANAGED_DUPLICATE_TYPES = {'PRD#': 'prd', 'PRFAQ#': 'prfaq', 'PROTOTYPE#': 'prototype'}
 
```

## Red

The test file run on this break (1 failed, 1 passed); this test's section, red at its own assertion:

```
____________________ test_the_fields_a_copy_never_inherits _____________________
voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py:1767: in test_the_fields_a_copy_never_inherits
    assert sorted(projects._DUPLICATE_DROPPED_FIELDS) == sorted([
E   AssertionError: assert ['base_title'...'job_id', ...] == ['base_title'...'job_id', ...]
E     
E     At index 6 diff: 'pk' != 'pin_form_id'
E     Right contains one more item: 'version_allocation_id'
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py::test_the_fields_a_copy_never_inherits
========================= 1 failed, 1 passed in 0.62s ==========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py .       [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py .       [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py .       [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

What it asserts: test the fields a copy never inherits. Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: a copy inherits its source's pin form id: `PIN_FORM_FIELD` removed from `_DUPLICATE_DROPPED_FIELDS` in `api/projects.py`. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
