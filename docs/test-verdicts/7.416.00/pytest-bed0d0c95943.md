---
item: 7.416.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix[s30-True]
digest: 6be4ce39bee59c662dd4ce9dc79360623debc9ea40a0bd228883c48a954ca0a3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 688a5a0a4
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
@@ -631,7 +631,7 @@
 
 
 def _within(value: object, most: int) -> bool:
-    return isinstance(value, int) and 0 < value <= most
+    return isinstance(value, int) and 0 < value < most
 
 
 def _expires_every_version(rule: Mapping[str, Any]) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migration_quiet_script.py:692: in test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix
E   AssertionError: assert False is True
E    +  where False = <function cache_expires at 0xe3156f9bfb60>(<MagicMock id='249681215867936'>, 'raw')
E    +    where <function cache_expires at 0xe3156f9bfb60> = <module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>.cache_expires
FAILED voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix[s30-True]
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The cache expires only by an enabled expiry of days on its prefix.
- **Real path.** The real dry run (`migrate_default.py`, `migration_quiet.py`) against moto's S3 lifecycle; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a rule of exactly the stack's days no longer counts (`_within`'s bound made exclusive)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.416.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.416.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.416.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.416.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
