---
item: 7.610.00
test: voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheLogsAndTheResult::test_a_run_failed_on_an_aws_call_logs_its_code_and_operation_never_its_message
digest: 6a683bafbfd2ac25315bd3640f53af199985f4dce78cbe176dd1de61e3440cc6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheLogsAndTheResult::test_a_run_failed_on_an_aws_call_logs_its_code_and_operation_never_its_message
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

no code and no operation In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -325,1 +325,1 @@
-    return {'error_code': str(code or 'unknown'), 'operation': str(error.operation_name or 'unknown')}
+    return {}
```

## Red

```
_ TestTheLogsAndTheResult.test_a_run_failed_on_an_aws_call_logs_its_code_and_operation_never_its_message _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py:326: in test_a_run_failed_on_an_aws_call_logs_its_code_and_operation_never_its_message
    assert logger.error.call_args_list == [call('Retention run failed', extra={
E   AssertionError: assert [call('Retent...lientError'})] == [call('Retent...: 'GetItem'})]
E     
E     At index 0 diff: call('Retention run failed', extra={'mode': 'retention', 'error_type': 'ClientError'}) != call('Retention run failed', extra={'mode': 'retention', 'error_type': 'ClientError', 'error_code': 'AccessDenied', 'operation': 'GetItem'})
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheLogsAndTheResult::test_a_run_failed_on_an_aws_call_logs_its_code_and_operation_never_its_message
============================== 1 failed in 0.90s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheLogsAndTheResult::test_a_run_failed_on_an_aws_call_logs_its_code_and_operation_never_its_message
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (no code and no operation).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert [call('Retent...lientError'})] == [call('Retent...: 'GetItem'})])
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
