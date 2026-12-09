---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_whole_source_erasure_sweeps_the_copies_of_its_folders_only
digest: e90a2e6bd2e621f0b2c575a3d6586d9e2bc1191379072cc538d90855f36ea3c4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2g1 of the migration into default: the erasure's reach to default's object copies, built before the copy that makes them (docs/multi-workspace.md, M2).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_whole_source_erasure_sweeps_the_copies_of_its_folders_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) A whole-source erasure never sweeps its folders' copies.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
index 54594d549..c10f74c73 100644
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -933,7 +933,7 @@ def _copies_target(scope: WorkspaceScope, prefixes: tuple[str, ...]) -> WholeSou
         copied = retention.migration_copy_key(prefix, scope)
         if copied is None:
             continue
-        (listed if retention.copy_kept_by_iam(copied, scope) else deleted).append(copied)
+        pass  # voc-eval3 break
     return WholeSourceTarget(scope, tuple(deleted), tuple(listed))
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_a_whole_source_erasure_sweeps_the_copies_of_its_folders_only _______
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:191: in test_a_whole_source_erasure_sweeps_the_copies_of_its_folders_only
    assert _keys(aws) == set(other_source)
E   AssertionError: assert {'ws/ws_01M9D...op/s1/v.json'} == {'ws/ws_01M9D...op/s1/v.json'}
E     
E     Extra items in the left set:
E     'ws/ws_01M9DASFQTZTQ645V6PZKV2KBS/silver/web/gone/20260101T000000000000Z-0a0b0c0d.json'
E     'ws/ws_01M9DASFQTZTQ645V6PZKV2KBS/raw/web/2026/01/01/gone.json'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,307+0000","service":"test-voc","workspace_id":"ws_01M9DASFQTZTQ645V6PZKV2KBS"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_whole_source_erasure_sweeps_the_copies_of_its_folders_only
============================== 1 failed in 0.51s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]

============================== 1 passed in 0.49s ===============================
```

## Reasons

- **Tests the item.** A whole source erasure sweeps the copies of its folders only.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a whole-source erasure never sweeps its folders' copies), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.386.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
