---
item: 7.416.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix[s30-True]
digest: 4f691d573d4a34863c6d5ef5552107415f56cfd6dec46b11ccf2288d2c2775d8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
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
@@ -585,7 +585,7 @@
 
 
 def _within(value: object, most: int) -> bool:
-    return isinstance(value, int) and 0 < value <= most
+    return isinstance(value, int) and 0 < value < most
 
 
 def _expires_every_version(rule: Mapping[str, Any]) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migration_quiet_script.py:690: in test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix
E   AssertionError: assert False is True
E    +  where False = <function cache_expires at 0xe5c5a52d81a0>(<MagicMock id='252637052488064'>, 'raw')
E    +    where <function cache_expires at 0xe5c5a52d81a0> = <module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>.cache_expires
FAILED voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix[s30-True]
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.36s =========================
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
