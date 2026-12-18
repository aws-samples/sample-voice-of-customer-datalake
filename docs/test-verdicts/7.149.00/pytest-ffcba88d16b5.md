---
item: 7.149.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_approval_flow_finished.py::test_at_the_approval_step_the_flow_is_not_finished_and_the_run_waits_there
digest: 46010aeb08079ab9160b7749daefd029c39127e91a98666b24338761655e8e6b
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

At the Understand template's approval step, the real run control says the flow is not finished and the run waits at
`flow:approval`. So a run whose coordinator finished goes to the step's decision point, where the draft is handed
on, and is never ended done instead. The end-to-end test stands this answer in with a patch; this test pins that
the conductor gives it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_approval_flow_finished.py::test_at_the_approval_step_the_flow_is_not_finished_and_the_run_waits_there
```

The command was run on the same scratch tree as this item's other verdicts (c0f32e83c plus f97d9f57's staged
runtime files, each `cmp`-equal). `-c`, `--rootdir` and the node id point into it (`<scratch>`). Interpreter:
CPython 3.15.2.

## Break

The conductor treats an end step at a person as done, in the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/flow/conductor.py
+++ b/voc-datalake/lambda/engineering/flow/conductor.py
@@ -566,7 +566,7 @@
     def _end(self, step: Step) -> StepState:
-        if step.params.get('status') != 'needs_human':
+        if step.params.get('status') != 'needs_human' or True:
             return self._state(step, DONE)
         if self._decided(step.id):
             return self._state(step, PASSED, reason='a person decided')
         return self._state(step, HUMAN, reason=f'the flow reached the decision point {step.title or step.id}')
 
```

## Red

```
__ test_at_the_approval_step_the_flow_is_not_finished_and_the_run_waits_there __
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_approval_flow_finished.py:17: in test_at_the_approval_step_the_flow_is_not_finished_and_the_run_waits_there
    assert (control.flow_finished(RUN), stop.point if stop else None) == (False, 'flow:approval')
E   AssertionError: assert (True, None) == (False, 'flow:approval')
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_approval_flow_finished.py::test_at_the_approval_step_the_flow_is_not_finished_and_the_run_waits_there
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_approval_flow_finished.py::test_at_the_approval_step_the_flow_is_not_finished_and_the_run_waits_there
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

## Reasons

- **tests_item**: on the Understand template's run, unpatched, the control answers `flow_finished` False and
  `flow_stop` `flow:approval`. That is exactly what makes the run wait at its approval step (where the draft is
  handed on) rather than end.
- **real_path**: the real `TableRunControl` and the real conductor over moto's table; there are no fakes.
- **fails_on_break**: with the end step at a person counted as done, the flow reads finished and no stop. That is red
  at its own assertion.
- **not_tautology**: the expected pair is a literal.
- **stable_3x**: three green runs, 1 passed each, with a fixed clock.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
