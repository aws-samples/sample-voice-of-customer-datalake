---
item: 7.149.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_draft_hand_on.py::test_only_the_supervisors_tick_sends_a_run_to_a_flows_decision_point
digest: 9f543bbc6a56e5574cbf0cc2eb7da010ed825b46483b4d46ea6cbcdacfc7d7a8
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

A run reaches its flow's approval step only inside the runtime function's tick, where the pack draft is handed on.
Of the supervisor's public methods, only `tick` can send a run to a `flow:` decision point (through `_flow_point` and
`_coordinator_done`). So the approval hook never fires from a function that cannot draft.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_draft_hand_on.py::test_only_the_supervisors_tick_sends_a_run_to_a_flows_decision_point
```

The command was run on the same scratch tree as this item's other verdicts (c0f32e83c plus a8ee22c9's staged
runtime files, each `cmp`-equal), with `-c`, `--rootdir` and the node id pointing into it (`<scratch>`).
Interpreter: CPython 3.15.2.

## Break

A public supervisor method reaches the decision point outside the tick (`wake` calls `_flow_point`), in the scratch
tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/supervisor.py
+++ b/voc-datalake/lambda/engineering/runtime/supervisor.py
@@ -1104,4 +1104,5 @@
         Nobody is woken in a run that ended, is past its 30 days or spent its budget: the message waits in the inbox
         (this runs outside the tick, so it checks the run itself rather than the tick's view of it).
         """
+        self._flow_point(run_id)
         if (self.control.stop_requested(run_id) or now - self.control.started_at(run_id) >= THIRTY_DAYS
```

(`supervisor.py` is not part of the change; it is shown as the file has it at c0f32e83c.)

## Red

```
_____ test_only_the_supervisors_tick_sends_a_run_to_a_flows_decision_point _____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_draft_hand_on.py:80: in test_only_the_supervisors_tick_sends_a_run_to_a_flows_decision_point
    assert {name for name in reaching if not name.startswith('_')} == {'tick'}
E   AssertionError: assert {'tick', 'wake'} == {'tick'}
E     
E     Extra items in the left set:
E     'wake'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_draft_hand_on.py::test_only_the_supervisors_tick_sends_a_run_to_a_flows_decision_point
============================== 1 failed in 0.58s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_draft_hand_on.py::test_only_the_supervisors_tick_sends_a_run_to_a_flows_decision_point
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

## Reasons

- **tests_item**: it pins where the approval hook can fire. The only senders to a `flow:` point are `_flow_point`
  and `_coordinator_done`, and of the public methods only `tick` reaches them. That is the property voc-lead asked
  for: a run reaches `flow:approval` only inside the runtime function.
- **real_path**: it reads the real `supervisor.py` source (an AST walk of its `Supervisor` class); there are no fakes.
- **fails_on_break**: a public method that reaches `_flow_point` (`wake`) shows in the reaching set. That is red at
  its own assertion.
- **not_tautology**: the expected sets are the test's literals.
- **stable_3x**: three green runs, 1 passed each. It is a static read.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
