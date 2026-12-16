---
item: 7.477.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_source_refused_for_its_date_has_its_read_closed
digest: c207f43cd08296cb8abb7dc84c3a9e3287d265af699c5db14536d99c6e6ad75e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2, option C part 1 (the owner's 12-08 decision on the processed/ copies' 90-day clock): each copy of an
archived import file carries its source's upload date (`voc-source-uploaded`, the source's LastModified in UTC), so
the cleanup can delete it on the source's own date. The stamp is part of what is put, digested, compared with a copy
there and read back: a copy there without it (an earlier M2's) stops as `copy_unstamped`, kept; another date or other
bytes as `object_differs`; a source with no date is refused `source_undated`, its read closed. No other family is
stamped.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_source_refused_for_its_date_has_its_read_closed
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's staged train 31 tree (25b4f4f77: 698db5706 with its landing fixes), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A source refused for its date leaves its GET open. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -423,7 +423,7 @@
     try:
         headers, tags = _kept_headers(family, source), _tags(s3, bucket, listed.key)
     except BaseException:
-        source['Body'].close()  # a refusal (``source_undated``) or a fault before the body is read: no open GET
+        pass
         raise
     header_sha = headers_digest(headers, tags)
     body, size = source['Body'], int(source.get('ContentLength', listed.size))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py:152: in test_a_source_refused_for_its_date_has_its_read_closed
E   assert [] == [True]
E     
E     Right contains one more item: True
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py::test_a_source_refused_for_its_date_has_its_read_closed
========================= 1 failed, 1 warning in 0.74s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py .   [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py .   [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_processed_stamp.py .   [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

## Reasons

- **tests_item**: an undated source is refused before its body is read, and its stream is closed once.
- **real_path**: the migration copy's own `import-processed` step (`scripts/workspaces/migrate_copy.py` through `migration_objects.py`'s `copy_object`, `copy_matches` and `source_stamp`) on moto's versioned import and raw buckets.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ef03e128 at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged), taken for voc-eval2 (voc-lead's 12:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
