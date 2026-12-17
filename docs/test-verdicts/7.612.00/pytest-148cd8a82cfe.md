---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_puts_a_new_row_invokes_asynchronously_and_reads_the_workers_version
digest: eb3edc721c41447974949dcc17363c839891044d50cc0778733018cc5b6a576f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_puts_a_new_row_invokes_asynchronously_and_reads_the_workers_version
```



## Break

The boto3 wiring invokes the worker synchronously.

```diff
diff --git a/voc-datalake/scripts/workspaces/erase_gone_copies.py b/voc-datalake/scripts/workspaces/erase_gone_copies.py
--- a/voc-datalake/scripts/workspaces/erase_gone_copies.py
+++ b/voc-datalake/scripts/workspaces/erase_gone_copies.py
@@ -311,7 +311,7 @@
         retention=lambda: retention_function(aws, deployment.resources),
         put_job=lambda row: put_job(aggregates, row),
         invoke=lambda function, event: aws.client('lambda').invoke(
-            FunctionName=function, InvocationType='Event', Payload=json.dumps(event).encode()),
+            FunctionName=function, InvocationType='RequestResponse', Payload=json.dumps(event).encode()),  # voc-eval break
         fail_job=lambda ws, job_id, why: fail_job(aggregates, ws, job_id, why, now().isoformat()),
         job=lambda ws, job_id: read_job(aggregates, ws, job_id),
         operator=lambda: m1.s0.applied_by(str(aws.client('sts').get_caller_identity()['Arn'])),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py F       [100%]
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py:275: in test_the_boto3_wiring_puts_a_new_row_invokes_asynchronously_and_reads_the_workers_version
E   AssertionError: assert ('voc-retenti...uestResponse') == ('voc-retention-fn', 'Event')
E     
E     At index 1 diff: 'RequestResponse' != 'Event'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_puts_a_new_row_invokes_asynchronously_and_reads_the_workers_version
========================= 1 failed, 1 warning in 0.64s =========================
```

## Green

After `erase_gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

## Reasons

- **Tests the item.** The boto3 wiring puts a new row invokes asynchronously and reads the workers version.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the boto3 wiring invokes the worker synchronously), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
