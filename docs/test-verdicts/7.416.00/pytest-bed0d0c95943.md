---
item: 7.416.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix[s30-True]
digest: 5365112726f0e02e82586f2713f992d8e39345ecb99fdc27f125d190dded5ca6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A: M1 counts the raw bucket's engineering checkout cache apart, and leaves it to its expiry only when the bucket truly expires it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix[s30-True]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

A rule of exactly the stack's days no longer counts (`_within`'s bound made exclusive).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -702,7 +702,7 @@
 
 
 def _within(value: object, most: int) -> bool:
-    return isinstance(value, int) and 0 < value <= most
+    return isinstance(value, int) and 0 < value < most
 
 
 def _expires_every_version(rule: Mapping[str, Any]) -> bool:
```

## Red

```
_ test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix[s30-True] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_script.py:731: in test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix
    assert quiet.cache_expires(s3, 'raw') is expires
E   AssertionError: assert False is True
E    +  where False = <function cache_expires at 0xebbf9b755a60>(<MagicMock id='259208189777232'>, 'raw')
E    +    where <function cache_expires at 0xebbf9b755a60> = <module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>.cache_expires
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix[s30-True]
============================== 1 failed in 1.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix[s30-True]
============================== 1 passed in 1.40s ===============================
```

```
============================== 1 passed in 1.37s ===============================
```

```
============================== 1 passed in 1.44s ===============================
```

## Reasons

- **Tests the item.** The cache expires only by an enabled expiry of days on its prefix.
- **Real path.** The real dry run (`migrate_default.py`, `migration_quiet.py`) against moto's S3 lifecycle; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a rule of exactly the stack's days no longer counts (`_within`'s bound made exclusive)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.416.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.416.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.416.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.416.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.416.00, taken for voc-eval/248 (voc-lead's 20:24 and the 20:27 split, which gave voc-eval2 the moved entries of 7.577.00's test files): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
