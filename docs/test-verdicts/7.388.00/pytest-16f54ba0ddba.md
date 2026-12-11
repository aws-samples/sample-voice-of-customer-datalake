---
item: 7.388.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_erase_matches_reaches_the_copy_only[author-WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SOURCE#web-copy0-True]
digest: 7bdb242f34684a11d21466e715505a13b4ae1cab902affed1250ce89b5eb097d
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2h1 of the migration into default: the erasure's reach to default's copies of the deployment's feedback items, built before the copy that makes them (M2h2), as 7.386.00 did for the objects.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_erase_matches_reaches_the_copy_only[author-WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SOURCE#web-copy0-True]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

The Python twin never accepts a copied item, unlike the Scan.

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -413,7 +413,7 @@
         if not _starts(pk, scope.prefix):
             return False
     elif not reaches_workspaces(field) and _starts(pk, WORKSPACE_KEY_PREFIX) and not (
-            copy is not None and _starts(pk, copy.prefix)):
+            False):
         return False
     if field == 'email':
         spellings = {value.strip().lower(), value}
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_erase_matches_reaches_the_copy_only[author-WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SOURCE#web-copy0-True] _
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:272: in test_erase_matches_reaches_the_copy_only
    assert retention.erase_matches(item, field, value, None, None, copy) is matched
E   AssertionError: assert False is True
E    +  where False = <function erase_matches at 0xeb931736a350>({'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SOURCE#web', 'sk': 'FEEDBACK#f1', 'author': 'Jane', 'source_id': 'f1', ...}, 'author', 'Jane', None, None, WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'))
E    +    where <function erase_matches at 0xeb931736a350> = retention.erase_matches
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_erase_matches_reaches_the_copy_only[author-WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SOURCE#web-copy0-True]
============================== 1 failed in 0.15s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]

============================== 1 passed in 0.10s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]

============================== 1 passed in 0.11s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]

============================== 1 passed in 0.11s ===============================
```

## Reasons

- **Tests the item.** Erase matches reaches the copy only.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py` and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the Python twin never accepts a copied item, unlike the Scan), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.388.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.388.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
