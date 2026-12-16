---
item: 7.335.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_pages_digest_records_are_written_before_its_checkpoint
digest: 8ede7c7213cb1fdb7d17ae812d9802847a60bd93ff24946a4c65ce490653a75f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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

The checkpoint is put before its page's digest records.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -5529,9 +5529,9 @@
 
 def put_checkpoint(workspaces: Any, row: Mapping[str, Any], records: Sequence[Mapping[str, Any]]) -> None:
     """The page's digest records, then the checkpoint (the lock's holder is the one writer: plain puts)."""
+    workspaces.put_item(Item=dict(row))
     for record in records:
         workspaces.put_item(Item=dict(record))
-    workspaces.put_item(Item=dict(row))
 
 
 #: The report's file name, before its step and time (M3's steps give their own: scripts/workspaces/migrate_cutover.py).
```

## Red

```
________ test_a_pages_digest_records_are_written_before_its_checkpoint _________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_runs.py:244: in test_a_pages_digest_records_are_written_before_its_checkpoint
    assert ('p', 'MIGRATION#t#s') not in rows_by_key(deployment.workspaces)  # no checkpoint past lost digests
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert ('p', 'MIGRATION#t#s') not in {('AUDIT#WS#ws_01M9ZBJHD99MT309ZA0H1EB34M', '2026-12-16T12:00:00.937106+00:00#90cbbadb8e06d239'): {'pk': 'AUDIT#WS#ws_...4M', 'META'): {'pk': 'WS#ws_01M9ZBJHD99MT309ZA0H1EB34M', 'sk': 'META', 'name': 'Default', 'slug': 'default', ...}, ...}
E    +  where {('AUDIT#WS#ws_01M9ZBJHD99MT309ZA0H1EB34M', '2026-12-16T12:00:00.937106+00:00#90cbbadb8e06d239'): {'pk': 'AUDIT#WS#ws_...4M', 'META'): {'pk': 'WS#ws_01M9ZBJHD99MT309ZA0H1EB34M', 'sk': 'META', 'name': 'Default', 'slug': 'default', ...}, ...} = rows_by_key(dynamodb.Table(name='voc-workspaces'))
E    +    where dynamodb.Table(name='voc-workspaces') = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfe4837d4e6c0>, meta=<function store_fo...1EB34M', workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={}).workspaces
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_pages_digest_records_are_written_before_its_checkpoint
============================== 1 failed in 1.22s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_pages_digest_records_are_written_before_its_checkpoint
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 1.14s ===============================
```

```
============================== 1 passed in 1.11s ===============================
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
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.335.00, for its own evaluator (voc-eval3), which kept only the wave: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.335.00: a later carry edited this test's file or its chain, which moved its digest. The Break is refitted: put_checkpoint is followed by another function now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.335.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.335.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
