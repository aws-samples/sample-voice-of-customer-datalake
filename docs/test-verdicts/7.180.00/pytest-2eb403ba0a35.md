---
item: 7.180.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_needs_human_read_fails.py::test_a_failed_pre_write_read_still_sends_the_run_to_its_point_and_calls_the_hook_once
digest: 11605105cede35107a9c5cb580f020db1c6adfc7532ba90704c10ae0f9d04dce
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The run control reads the run before sending it to a decision point, to tell an arrival at the approval step from a
run already waiting there. That read can no longer keep a run from its decision point. A failed read is logged and
counts as an arrival: the point is written and the approval hook is called once.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_needs_human_read_fails.py::test_a_failed_pre_write_read_still_sends_the_run_to_its_point_and_calls_the_hook_once
```

The command was run on a scratch tree: 604676af8 (the commit the change is staged on, a descendant of c0f32e83c)
plus the staged `engineering/runtime/runs.py` and the test file, each checked byte-equal with `cmp`. `-c`,
`--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

A failed read counts as "already waiting", so the approval hook is skipped, in the scratch tree:

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/runs.py b/voc-datalake/lambda/engineering/runtime/runs.py
--- a/voc-datalake/lambda/engineering/runtime/runs.py
+++ b/voc-datalake/lambda/engineering/runtime/runs.py
@@ -959,7 +959,7 @@
         except (ClientError, BotoCoreError):
             logger.exception('engineering runtime: the run could not be read before its decision point',
                              extra={'run_id': run_id, 'decision_point': reason})
-            return False
+            return True
         return run is not None and run.status == 'needs_human' and run.waiting_at == reason
 
     def _approval(self, run_id: str, reason: str) -> None:
```

## Red

```
_ test_a_failed_pre_write_read_still_sends_the_run_to_its_point_and_calls_the_hook_once _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_needs_human_read_fails.py:37: in test_a_failed_pre_write_read_still_sends_the_run_to_its_point_and_calls_the_hook_once
    assert ((run.status, run.waiting_at), reached) == (('needs_human', 'flow:approval'), [RUN])
E   AssertionError: assert (('needs_huma...pproval'), []) == (('needs_huma...8K4M6P9T0AB'])
E     
E     At index 1 diff: [] != ['01JD3R4NZXQ7Y2W8K4M6P9T0AB']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_needs_human_read_fails.py::test_a_failed_pre_write_read_still_sends_the_run_to_its_point_and_calls_the_hook_once
============================== 1 failed in 0.93s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_needs_human_read_fails.py::test_a_failed_pre_write_read_still_sends_the_run_to_its_point_and_calls_the_hook_once
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

## Reasons

- **tests_item**: with the pre-write read failing once, the run still ends at `needs_human` / `flow:approval` and the
  hook is called exactly once with the run's id. Not stuck, not undrafted.
- **real_path**: the real `TableRunControl.needs_human` on moto. The read's failure is injected as DynamoDB raises
  it (the AWS edge), and the hook is a recorder (the hand-on edge).
- **fails_on_break**: with a failed read counted as waiting, the hook is never called. That is red at its own
  assertion.
- **not_tautology**: the expected status, point and run id are literals.
- **stable_3x**: three green runs, 1 passed each, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.180.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
