---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_refuses_a_worker_its_configuration_reads_too_old
digest: ec849f17aa4a86cc2bb6d02b85aa971978b3e92d4a9847e5c90ebe10932fdefd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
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
============================== 1 failed in 2.04s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_refuses_a_worker_its_configuration_reads_too_old
============================== 1 passed in 2.02s ===============================
```

```
============================== 1 passed in 2.00s ===============================
```

```
============================== 1 passed in 2.03s ===============================
```

## Reasons

- **Tests the item.** The boto3 wiring refuses a worker its configuration reads too old.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a too-old worker's refusal reports its function name as its version), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
