---
item: 7.180.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_needs_human_read_fails.py::test_a_failed_pre_write_read_still_sends_the_run_to_its_point_and_calls_the_hook_once
digest: 3dcff85080bfdcc56f11268fa318a4feaebd263e2e16e1942969e9ab19d54766
verdict: ACCEPT
evaluator: voc-eval/79
author: voc-mp-b/author
sha: 265072766
tree: 7606f785fc841c4369e7e34c52facc6b9b0eccb7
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
@@ -943,7 +943,7 @@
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
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_needs_human_read_fails.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_needs_human_read_fails.py:37: in test_a_failed_pre_write_read_still_sends_the_run_to_its_point_and_calls_the_hook_once
E   AssertionError: assert (('needs_huma...pproval'), []) == (('needs_huma...8K4M6P9T0AB'])
E     
E     At index 1 diff: [] != ['01JD3R4NZXQ7Y2W8K4M6P9T0AB']
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_needs_human_read_fails.py::test_a_failed_pre_write_read_still_sends_the_run_to_its_point_and_calls_the_hook_once
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_needs_human_read_fails.py . [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_needs_human_read_fails.py . [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_needs_human_read_fails.py . [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
- **Judged again** by voc-eval/79 on tree 7606f785 (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
