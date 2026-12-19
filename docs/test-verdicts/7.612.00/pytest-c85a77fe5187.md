---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_refuses_a_worker_its_configuration_reads_too_old
digest: 08365c5fbcec9c64de0acd0502ccd1c8e9d7fa55a3cee75982178931cbd0dd4f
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

3h-M3, the owner's item 1, release (ii): the operator's command that starts 7.611.00's erase_gone_copies, its docs and M3's runbook step.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_refuses_a_worker_its_configuration_reads_too_old
```



## Break

A too-old worker's refusal reports its function name as its version.

```diff
diff --git a/voc-datalake/scripts/workspaces/erase_gone_copies.py b/voc-datalake/scripts/workspaces/erase_gone_copies.py
--- a/voc-datalake/scripts/workspaces/erase_gone_copies.py
+++ b/voc-datalake/scripts/workspaces/erase_gone_copies.py
@@ -252,5 +252,5 @@
     if retention is None:
         return '', {'reason': NO_RETENTION}
     if not runs_the_mode(retention[1]):
-        return retention[0], {'reason': RETENTION_TOO_OLD, 'retention_version': retention[1]}
+        return retention[0], {'reason': RETENTION_TOO_OLD, 'retention_version': retention[0]}  # voc-eval break
     return retention[0], None
```

## Red

```
____ test_the_boto3_wiring_refuses_a_worker_its_configuration_reads_too_old ____
<scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py:312: in test_the_boto3_wiring_refuses_a_worker_its_configuration_reads_too_old
    assert (report['status'], report['reason'], report['retention_version']) == (
E   AssertionError: assert ('refused', '...retention-fn') == ('refused', '...d', '7.610.0')
E     
E     At index 2 diff: 'voc-retention-fn' != '7.610.0'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_refuses_a_worker_its_configuration_reads_too_old
============================== 1 failed in 1.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_refuses_a_worker_its_configuration_reads_too_old
============================== 1 passed in 1.88s ===============================
```

```
============================== 1 passed in 1.97s ===============================
```

```
============================== 1 passed in 1.98s ===============================
```

## Reasons

- **Tests the item.** The boto3 wiring refuses a worker its configuration reads too old.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a too-old worker's refusal reports its function name as its version), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
