---
item: 7.335.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_pages_digest_records_are_written_before_its_checkpoint
digest: a4032b2fb91348cf2234a47cdd5ca29251acd113e80facf376dabc04beda107b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 4346cfeeda48c35478e65ac259bfc09d0c5d05ab
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2d of the migration into default: the copy's engine and its first family copy: each row under default's keys (voc-aggregates' `pk` and `metric_type`), a different item at default's key stopping its family, a page's keyed digests written before its checkpoint, a walk cut by its page cap resuming there.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_pages_digest_records_are_written_before_its_checkpoint
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

The checkpoint is written before the page's digest records.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 8ee0b0409..65bbffca7 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -839,9 +839,9 @@ def read_item(table: Any, item: Mapping[str, Any]) -> Mapping[str, Any] | None:
 
 def put_checkpoint(workspaces: Any, row: Mapping[str, Any], records: Sequence[Mapping[str, Any]]) -> None:
     """The page's digest records, then the checkpoint (the lock's holder is the one writer: plain puts)."""
+    workspaces.put_item(Item=dict(row))
     for record in records:
         workspaces.put_item(Item=dict(record))
-    workspaces.put_item(Item=dict(row))
 
 
 def parse_args(argv: list[str] | None) -> argparse.Namespace:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_a_pages_digest_records_are_written_before_its_checkpoint _________
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py:244: in test_a_pages_digest_records_are_written_before_its_checkpoint
    assert ('p', 'MIGRATION#t#s') not in rows_by_key(deployment.workspaces)  # no checkpoint past lost digests
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert ('p', 'MIGRATION#t#s') not in {('AUDIT#WS#ws_01M9316M13AZFYV8SKE187B5ZJ', '2026-12-05T12:00:00.547572+00:00#1684701108feb90b'): {'pk': 'AUDIT#WS#ws_...ZJ', 'META'): {'pk': 'WS#ws_01M9316M13AZFYV8SKE187B5ZJ', 'sk': 'META', 'name': 'Default', 'slug': 'default', ...}, ...}
E    +  where {('AUDIT#WS#ws_01M9316M13AZFYV8SKE187B5ZJ', '2026-12-05T12:00:00.547572+00:00#1684701108feb90b'): {'pk': 'AUDIT#WS#ws_...ZJ', 'META'): {'pk': 'WS#ws_01M9316M13AZFYV8SKE187B5ZJ', 'sk': 'META', 'name': 'Default', 'slug': 'default', ...}, ...} = rows_by_key(dynamodb.Table(name='voc-workspaces'))
E    +    where dynamodb.Table(name='voc-workspaces') = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf7f3d507d170>, meta=<function store_fo...87B5ZJ', workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={}).workspaces
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-05 12:00:00,551+0000","service":"test-shared","workspace_id":"ws_01M9316M13AZFYV8SKE187B5ZJ"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_pages_digest_records_are_written_before_its_checkpoint
============================== 1 failed in 0.71s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]

============================== 1 passed in 0.61s ===============================
```

## Reasons

- **Tests the item.** A pages digest records are written before its checkpoint.
- **Real path.** The real copy engine (`scripts/workspaces/migration_copy.py`) and its runs step over moto DynamoDB and KMS; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the checkpoint is written before the page's digest records), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.335.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): this test's file is unchanged, but it imports the migration suites' shared helper `lambda/shared/test/migrate_scripts.py`, which 7.346.00 (M2 #5/#6) and the train's rebuild of 7.342.00 to 7.345.00 changed, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
