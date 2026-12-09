---
item: 7.478.00
test: voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_page_judges_default_copies_only_and_counts_without_keys
digest: 1eb592b3cc4d9efde17cd8ae2808b94734c5259d4762f9f0da6126e18caac4d8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 07e3d7e4e
tree: ef03e12803a51cfe802353fe7f9d32888735fc65
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, option C part 2 (the owner's 12-08 decision; voc-lead's 18:46 (b)): `expire_processed.py
expire-processed [--apply]` deletes each of default's processed copies on its source's own date (90 days, at the next
day's midnight UTC). Opening checks by name before any write; each copy judged by a HEAD (due, waiting, unstamped,
malformed); a due copy deleted as the bucket's rule deletes (a delete marker, only while the version read is current,
an upload landed in between never hidden), under one hold of the migration lock per page with a due copy; each delete's
contentless record pending before and deleted or changed after; a refusal or an AWS fault stops by name with its
counts; a completed apply settles the records a stop left pending as `not_current`; an applied run recorded with its
operator.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_page_judges_default_copies_only_and_counts_without_keys
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's staged train 31 tree (25b4f4f77: 698db5706 with its landing fixes), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A page lists every workspace's keys, not default's processed copies. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_processed_expiry.py
+++ b/voc-datalake/scripts/workspaces/migration_processed_expiry.py
@@ -103,1 +103,1 @@
-    listed, last = objects.listing_page(s3, bucket, copies_prefix(ws), after, limit)
+    listed, last = objects.listing_page(s3, bucket, 'ws/', after, limit)
```

## Red

```
________ test_a_page_judges_default_copies_only_and_counts_without_keys ________
<scratch>/voc-datalake/lambda/shared/test/test_migration_processed_expiry.py:131: in test_a_page_judges_default_copies_only_and_counts_without_keys
    assert ({copy.key: copy.verdict for copy in judged}, last) == (
E   AssertionError: assert ({'ws/other/p...', ...}, None) == ({'ws/ws_01M9...ormed'}, None)
E     
E     At index 0 diff: {'ws/other/processed/reviews_a/old.csv': 'unstamped', 'ws/ws_01M98602E47SBH5HYT2TQGZP8M/processed/reviews_a/mine.csv': 'unstamped', 'ws/ws_01M98602E47SBH5HYT2TQGZP8M/processed/reviews_a/new.csv': 'waiting', 'ws/ws_01M98602E47SBH5HYT2TQGZP8M/processed/reviews_a/odd.csv': 'malformed', 'ws/ws_01M98602E47SBH5HYT2TQGZP8M/processed/reviews_a/old.csv': 'due'} != {'ws/ws_01M98602E47SBH5HYT2TQGZP8M/processed/reviews_a/old.csv': 'due', 'ws/ws_01M98602E47SBH5HYT2TQGZP8M/processed/reviews_a/new.csv': 'waiting', 'ws/ws_01M98602E47SBH5HYT2TQGZP8M/processed/reviews_a/...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_page_judges_default_copies_only_and_counts_without_keys
============================== 1 failed in 0.71s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_processed_expiry.py::test_a_page_judges_default_copies_only_and_counts_without_keys
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

## Reasons

- **tests_item**: the page judges default's four copies only (not the deployment's, not another workspace's), and its counts name no key.
- **real_path**: option C part 2's own logic (`scripts/workspaces/migration_processed_expiry.py`, loaded as its runner expire_processed.py loads it) on moto's versioned import bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ef03e128 at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
