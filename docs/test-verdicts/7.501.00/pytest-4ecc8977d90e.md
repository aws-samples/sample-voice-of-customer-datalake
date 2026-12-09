---
item: 7.501.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_refuses_import_processed_by_name_before_any_read[apply]
digest: f55762a4d086b1df3cc21fb481cbfd4665951b969107d0ebc14002acb55b883c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3: M3's delta for the `memory-imports` step; import-processed still refused there, its reason written.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_refuses_import_processed_by_name_before_any_read[apply]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `NO_DELTA_PREFIX_STEPS: Final = frozenset({PROCESSED_PLAN.step})` became `NO_DELTA_PREFIX_STEPS: Final = frozenset()  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2755,7 +2755,7 @@
 #: the ingestor skips such keys or the cut-over waits for their events (voc-lead's call), the delta copies none.
 #: ``memory-imports`` runs: its copies fire no trigger (the raw bucket's ``ws/`` rules are the product documents'
 #: extensions), and a page is written once and never rewritten or deleted.
-NO_DELTA_PREFIX_STEPS: Final = frozenset({PROCESSED_PLAN.step})
+NO_DELTA_PREFIX_STEPS: Final = frozenset()  # voc-eval3 break
 
 
 def objects_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____ test_the_delta_refuses_import_processed_by_name_before_any_read[apply] ____
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:363: in test_the_delta_refuses_import_processed_by_name_before_any_read
    assert (report['status'], report.get('reason')) == ('refused', 'delta_not_built')
E   AssertionError: assert ('ready', None) == ('refused', 'delta_not_built')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_refuses_import_processed_by_name_before_any_read[apply]
========================= 2 failed, 24 passed in 4.24s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.87s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.84s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.97s ===============================
```

## Reasons

Each copy into the import bucket fires its trigger, an event the ingestor may handle after the cut-over opened default's writes, and then import the file's rows again: until that is settled the delta copies none, and never reports a walk done that did not walk (M2's checkpoint is not the pass's). This case: `apply`. Real path: M2's and M3's prefix steps (scripts/workspaces/migrate_copy.py, memory-imports and import-processed) over moto's buckets; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
