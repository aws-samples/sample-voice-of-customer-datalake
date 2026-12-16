---
item: 7.335.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_an_applied_copy_writes_each_row_under_defaults_keys_and_nothing_else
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_an_applied_copy_writes_each_row_under_defaults_keys_and_nothing_else
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

`put_new` says a new item was not written: it answers False even when its conditional put went in.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -5322,7 +5322,8 @@
 def put_new(table: Any, item: Mapping[str, Any], *, keys: Sequence[str] = copier.DEFAULT_TABLE_KEYS) -> bool:
     """Put ``item`` only if its key is new (``keys[0]``, the table's partition attribute, absent there); False when it
     is taken (anything else raises)."""
-    return _put_if(table, item, 'attribute_not_exists(#partition)', {'#partition': keys[0]})
+    _put_if(table, item, 'attribute_not_exists(#partition)', {'#partition': keys[0]})
+    return False
 
 
 def _put_if(table: Any, item: Mapping[str, Any], condition: str, names: Mapping[str, str],
```

## Red

```
__ test_an_applied_copy_writes_each_row_under_defaults_keys_and_nothing_else ___
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_runs.py:74: in test_an_applied_copy_writes_each_row_under_defaults_keys_and_nothing_else
    assert report['families'] == {name: {'read': n, 'copied': n, 'already': 0, 'changed': 0}
E   AssertionError: assert {'source_runs...ged': 0}, ...} == {'source_runs...ged': 0}, ...}
E     
E     Differing items:
E     {'scraper_runs': {'read': 1, 'copied': 0, 'already': 1, 'changed': 0}} != {'scraper_runs': {'read': 1, 'copied': 1, 'already': 0, 'changed': 0}}
E     {'source_runs': {'read': 2, 'copied': 0, 'already': 2, 'changed': 0}} != {'source_runs': {'read': 2, 'copied': 2, 'already': 0, 'changed': 0}}
E     {'web_review_methods': {'read': 1, 'copied': 0, 'already': 1, 'changed': 0}} != {'web_review_methods': {'read': 1, 'copied': 1, 'already': 0, 'changed': 0}}
E     {'import_runs': {'read': 1, 'copied': 0, 'already': 1, 'changed': 0}} != {'import_runs': {'read': 1, 'copied': 1, 'alr...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_an_applied_copy_writes_each_row_under_defaults_keys_and_nothing_else
============================== 1 failed in 1.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_an_applied_copy_writes_each_row_under_defaults_keys_and_nothing_else
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

```
============================== 1 passed in 1.07s ===============================
```

## Reasons

- **Tests the item.** An applied copy writes each row under defaults keys and nothing else.
- **Real path.** The real copy engine (`scripts/workspaces/migration_copy.py`) and its runs step over moto DynamoDB and KMS; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_copy.py` line 579, one condition changed: `return True` becomes `return False`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.335.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): this test's file is unchanged, but it imports the migration suites' shared helper `lambda/shared/test/migrate_scripts.py`, which 7.346.00 (M2 #5/#6) and the train's rebuild of 7.342.00 to 7.345.00 changed, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved this test's digest and the lines its recorded break changed): the break remade on today's code, the same change, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.335.00, for its own evaluator (voc-eval3), at our third split of its moved entries: a later carry (voc-mp-c's wave P1 to P5) edited this test's file or its chain, which moved its digest; the Break above is the earlier verdict's own wall, refitted to lines the wave rewrote. The Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.335.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.335.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now (put_new now hands its conditional put to `_put_if`, which M3's `replace_ours` shares, so the break is in put_new). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.335.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
