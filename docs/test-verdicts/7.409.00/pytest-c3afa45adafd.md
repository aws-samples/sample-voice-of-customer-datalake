---
item: 7.409.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
digest: c5df5f1f4b1be568b6f18ebea32ea51868d862a3d85e749bec824bad11b4cc01
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: a2c912d0554c7f5fe37f77345fa5c3a9979cb2fa
tree: 80f07eda920e787a1b18f19533501e48bfb1c330
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the projects' objects (the voc-projects wave, P2): each object a project's rows name is copied under default's ws/{d}/ prefix before the row, and the row rewritten to name the copy, e…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
```

## Break

In `voc-datalake/scripts/workspaces/migration_row_objects.py`, `return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.target, copied))` became `return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.source, copied))`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
index fc5fc1b62..f1fecbfbe 100644
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -284,4 +284,4 @@ def copy_row_object(s3: Any, bucket: str, ws: str, move: Move, data_key: bytes,
         outcome = REMOVED if there else MISSING
         return outcome, missing_digest(data_key, move, outcome)
     copied = engine.copy_object(s3, bucket, ws, move.family, listed, renew, target=move.target, changed_ok=True)
-    return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.target, copied))
+    return copied.outcome, copier.keyed_digest(data_key, engine.object_record(move.source, copied))
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers ________
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:246: in test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
    assert (record['object_count'], sorted(digests)) == (4, sorted(expected))
E   AssertionError: assert (Decimal('4')...634c3d4cca7']) == (4, ['34d345b...6e96f54e074'])
E     
E     At index 1 diff: ['1672eec8cadb2537719b214fbe051fd0bb49e8b2bfcf325ec7f7fe2d893e648b', '4ba4db613effbe79b8272e5927a644301da640e1fea4a98db1a50f5d37b7081f', '68f47fb4fdd5a499e92c7df630ad69b3f95969360dfcde2cffe7b94b0eadc319', 'fb9fbfea61cf1603e3b903e544774b0e6a15aafe06e9ab266b18a634c3d4cca7'] != ['34d345bf1fc49e00bc7f1b7f353205e8aef6a18212cf6781b4bdb28249833ee1', '5d2f89c6ba34e068215cec37c863035b09ed84fea0cb74848c7c3ea3cc5cd67f', '5f0c48bfe0eae73c2b9b5feac03843b68540f83fb1edf37d51d9532ef206bd35', '6a8280343c827a1adf5564b95ecc4798b6c152246143b6f3cda4f6e96f54e074']
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers
======================== 2 failed, 163 passed in 30.85s ========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 2.23s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.50s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]

============================== 1 passed in 1.49s ===============================
```

## Reasons

`test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
