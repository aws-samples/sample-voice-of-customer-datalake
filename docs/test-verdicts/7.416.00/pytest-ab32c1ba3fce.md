---
item: 7.416.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_only_the_cache_is_left_to_its_expiry
digest: 826507e6c13866f29a09bc1ce35ffe18513cdd3973627d92cf9ba6bd03f67cf4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_only_the_cache_is_left_to_its_expiry
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

Every prefix of the bucket is left to expiry, not only the cache.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -662,7 +662,7 @@
 
 def cache_left_to_expiry(counts: Mapping[str, PrefixCount]) -> dict[str, PrefixCount]:
     """A copy of ``counts`` with the cache counted as left to its expiry (``ttl``): its bucket expires it."""
-    return {name: replace(entry, kind=TTL) if name == ENGINEERING_CACHE_PREFIX else entry
+    return {name: replace(entry, kind=TTL)
             for name, entry in counts.items()}
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migration_quiet_script.py:706: in test_only_the_cache_is_left_to_its_expiry
E   AssertionError: assert {'engineering...'raw/': 'ttl'} == {'engineering...aw/': 'moves'}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'raw/': 'ttl'} != {'raw/': 'moves'}
E     {'engineering/': 'ttl'} != {'engineering/': 'blocker'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_only_the_cache_is_left_to_its_expiry
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Only the cache is left to its expiry.
- **Real path.** The real dry run (`migrate_default.py`, `migration_quiet.py`) against moto's S3 lifecycle; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (every prefix of the bucket is left to expiry, not only the cache), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.416.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.416.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
