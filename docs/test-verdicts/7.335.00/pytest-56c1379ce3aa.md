---
item: 7.335.00
test: voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_pages_digest_records_are_one_per_family_packed_and_fit_one_item
digest: db45af5f62175f9070b33d46dbd099e08991c09f42b067bfc7203ea4d0a4ab33
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 98abe1c1168fd71cfcd6df4c9f2e7b138fbace20
tree: 4e627c849a6d1de034618ed492ec5762aad55473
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_pages_digest_records_are_one_per_family_packed_and_fit_one_item
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

A family with no digest on the page gets no record (a redone page's earlier record is left).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index d0950a339..793563cd4 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -327,7 +327,7 @@ def digest_records(ws: str, table: str, step: str, page: int, families: Mapping[
     base = checkpoint_key(ws, table, step)
     return [{'pk': base['pk'], 'sk': f"{base['sk']}#digests#{page:06}#{name}", 'family': name,
              'count': len(counts.digests), 'digests': b''.join(_digest_bytes(digest) for digest in counts.digests)}
-            for name, counts in families.items()]
+            for name, counts in families.items() if counts.digests]
 
 
 def _digest_bytes(digest: str) -> bytes:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_pages_digest_records_are_one_per_family_packed_and_fit_one_item ____
voc-datalake/lambda/shared/test/test_migration_copy.py:231: in test_a_pages_digest_records_are_one_per_family_packed_and_fit_one_item
    assert [(record['sk'], record['count']) for record in records] == [
E   AssertionError: assert [('MIGRATION#...circuits', 1)] == [('MIGRATION#...ort_runs', 0)]
E     
E     Right contains one more item: ('MIGRATION#voc-aggregates#runs#digests#000007#import_runs', 0)
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_pages_digest_records_are_one_per_family_packed_and_fit_one_item
============================== 1 failed in 0.33s ===============================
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

voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]

============================== 1 passed in 0.28s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]

============================== 1 passed in 0.29s ===============================
```

## Reasons

- **Tests the item.** A pages digest records are one per family packed and fit one item.
- **Real path.** The real copy engine (`scripts/workspaces/migration_copy.py`) and its runs step over moto DynamoDB and KMS; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a family with no digest on the page gets no record (a redone page's earlier record is left)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.335.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): this test's file is unchanged, but it imports the migration suites' shared helper `lambda/shared/test/migrate_scripts.py`, which 7.346.00 (M2 #5/#6) and the train's rebuild of 7.342.00 to 7.345.00 changed, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
