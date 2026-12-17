---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_tombstone_naming_no_workspace_id_reads_the_deployments_job_only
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_tombstone_naming_no_workspace_id_reads_the_deployments_job_only
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

a job read outside the deployment's partition In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/erased_items.py
+++ b/voc-datalake/lambda/shared/erased_items.py
@@ -115,1 +115,1 @@
-    partitions = [ERASURE_JOB_PK, *([erasure_job_pk(scope)] if scope is not None else [])]
+    partitions = [ERASURE_JOB_PK, *([erasure_job_pk(scope)] if scope is not None else ['WS#x#JOB#erasure'])]
```

## Red

```
_ test_an_old_tombstone_naming_no_workspace_id_reads_the_deployments_job_only __
<scratch>/voc-datalake/lambda/shared/test/test_erased_items.py:164: in test_an_old_tombstone_naming_no_workspace_id_reads_the_deployments_job_only
    assert [pk for pk, _sk in rows.read if pk.endswith('JOB#erasure')] == ['JOB#erasure']
E   AssertionError: assert ['JOB#erasure...#JOB#erasure'] == ['JOB#erasure']
E     
E     Left contains one more item: 'WS#x#JOB#erasure'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_tombstone_naming_no_workspace_id_reads_the_deployments_job_only
============================== 1 failed in 1.39s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_tombstone_naming_no_workspace_id_reads_the_deployments_job_only
============================== 1 passed in 1.36s ===============================
```

```
============================== 1 passed in 1.36s ===============================
```

```
============================== 1 passed in 1.37s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (a job read outside the deployment's partition).
- **real_path**: it drives the product's own code (erased_items.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert ['JOB#erasure...#JOB#erasure'] == ['JOB#erasure'])
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
