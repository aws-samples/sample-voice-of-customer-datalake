---
item: 7.149.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_tick_hook.py::test_the_tick_hooks_the_draft_on_its_supervisors_run_control
digest: c73c310e72f3580ab59fa279bd38713e40eb056d59f3b3ebfa5c778db8936395
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: c0f32e83c
tree: 16a45ffd276861d29f253c5b07654ccc386a1ee5
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The approval step's pack draft is hooked on the supervisor's run control only in the runtime function's `tick`, the
one path that sends a run to its flow's decision points. The start and delivery functions build the same supervisor
with no hook, so they never hand on a draft they could not run.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_tick_hook.py::test_the_tick_hooks_the_draft_on_its_supervisors_run_control
```

The command was run on a scratch tree: c0f32e83c plus the change's staged runtime files from the final tree 16a45ffd
(`handler.py`, `runs.py`, `understand_end.py` and the four test files), each checked byte-equal with `cmp`. `-c`,
`--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The runtime's `tick` no longer sets the hook, in the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/handler.py
+++ b/voc-datalake/lambda/engineering/runtime/handler.py
@@ -366,3 +366,2 @@
     supervisor = _supervisor()
-    _hook_approval(supervisor)
     statuses = supervisor.tick(int(now))
```

The same break leaves `test_a_run_waiting_at_its_approval_step_drafts_its_packs` green. It calls `draft_pack`
directly, below the hook. The end-to-end chain is held by this test together with three others I accepted for this
item:
- `tick` sets the hook (this test);
- only `tick` reaches a flow decision point (`test_only_the_supervisors_tick_sends_a_run_to_a_flows_decision_point`);
- reaching the approval step calls the hook once (`test_reaching_the_approval_step_calls_on_approval_once`);
- the hook's draft runs at the approval step (`test_a_run_waiting_at_its_approval_step_drafts_its_packs`).

All four files are green on this tree (24 passed).

## Red

```
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
collected 1 item
_________ test_the_tick_hooks_the_draft_on_its_supervisors_run_control _________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tick_hook.py:31: in test_the_tick_hooks_the_draft_on_its_supervisors_run_control
E   assert [None] == [<function _d...eaf664ce1590>]
E     
E     At index 0 diff: None != <function _draft_at_approval at 0xeaf664ce1590>
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tick_hook.py::test_the_tick_hooks_the_draft_on_its_supervisors_run_control
============================== 1 failed in 0.19s ===============================
```

## Green

Restored from a byte copy (`cmp` equal to the staged file), then three runs:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tick_hook.py::test_the_tick_hooks_the_draft_on_its_supervisors_run_control
============================== 1 passed in 0.15s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tick_hook.py::test_the_tick_hooks_the_draft_on_its_supervisors_run_control
============================== 1 passed in 0.14s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_tick_hook.py::test_the_tick_hooks_the_draft_on_its_supervisors_run_control
============================== 1 passed in 0.14s ===============================
```

## Reasons

- **tests_item**: it runs the runtime's own `tick` action and asserts that the supervisor's run control holds
  `_draft_at_approval` as its hook while the tick runs. That is where, and only where, the draft is hooked.
- **real_path**: the real handler `tick` action and `_hook_approval`. The supervisor's `tick` is a recorder of the
  control it sees, the edge to the rest of the run.
- **fails_on_break**: without the hook call, the control's hook is `None`. That is red at its own assertion.
- **not_tautology**: the expected value is the handler's own named function, compared by identity with what the
  control holds, not a value computed by the code under test.
- **stable_3x**: three green runs, 1 passed each, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark.
