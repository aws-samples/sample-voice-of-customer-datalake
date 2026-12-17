---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_workspace_tombstone_reads_its_job_where_the_erasure_wrote_it
digest: c5652a6753498d66e9ab735a8931ae406ca8d3d3fe38bc0a2c7bc414d45b2846
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_workspace_tombstone_reads_its_job_where_the_erasure_wrote_it
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the workspace's job partition never read In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/erased_items.py
+++ b/voc-datalake/lambda/shared/erased_items.py
@@ -115,1 +115,1 @@
-    partitions = [ERASURE_JOB_PK, *([erasure_job_pk(scope)] if scope is not None else [])]
+    partitions = [ERASURE_JOB_PK]
```

## Red

```
___ test_an_old_workspace_tombstone_reads_its_job_where_the_erasure_wrote_it ___
<scratch>/voc-datalake/lambda/shared/test/test_erased_items.py:155: in test_an_old_workspace_tombstone_reads_its_job_where_the_erasure_wrote_it
    assert refusal(rows, 'web', 'f1', WS, AFTER) is None
E   AssertionError: assert Refusal(kind=None, deleted_at='2026-12-15T12:00:00+00:00') is None
E    +  where Refusal(kind=None, deleted_at='2026-12-15T12:00:00+00:00') = refusal(<shared.test.test_erased_items.Rows object at 0xf0bea6405010>, 'web', 'f1', 'ws_01M98602E47SBH5HYT2TQGZP8M', datetime.datetime(2026, 12, 15, 12, 5, tzinfo=datetime.timezone.utc))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_workspace_tombstone_reads_its_job_where_the_erasure_wrote_it
============================== 1 failed in 1.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_workspace_tombstone_reads_its_job_where_the_erasure_wrote_it
============================== 1 passed in 1.40s ===============================
```

```
============================== 1 passed in 1.40s ===============================
```

```
============================== 1 passed in 1.38s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the workspace's job partition never read).
- **real_path**: it drives the product's own code (erased_items.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert Refusal(kind=None, deleted_at='2026-12-15T12:00:00+00:00') is None)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
