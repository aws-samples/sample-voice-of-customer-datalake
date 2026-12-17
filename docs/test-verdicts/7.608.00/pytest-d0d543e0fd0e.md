---
item: 7.608.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_divide_floor_bug_runs_from_the_hunt_to_its_pull_request_with_every_steps_assertions
digest: eb3ea56dd9c01a9de56e59865d952a33d8d94b16b7c20ad902b8cc7be02e849a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 46489e50f90811404f99f38f46b82e12312cf818
tree: 2f0adac58e26357d6b5ea53988a193ba3ce8f14c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan's part B, the plan check (train 61; voc-lead's 17:49: option P, the plan as a record, at most two returns to the planner, then a person).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_divide_floor_bug_runs_from_the_hunt_to_its_pull_request_with_every_steps_assertions
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A ready plan check takes a task for its planner (the hunter) instead of the plan reviewer, so the reviewer's post at the check is refused and the check never completes. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/flow/conductor.py
+++ b/voc-datalake/lambda/engineering/flow/conductor.py
@@ -696,1 +696,1 @@
-        return self._state(step, READY, roles=(PLAN_REVIEWER,))
+        return self._state(step, READY, roles=(planner,))  # voc-eval2 break
```

## Red

```
_ test_divide_floor_bug_runs_from_the_hunt_to_its_pull_request_with_every_steps_assertions _
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py:43: in test_divide_floor_bug_runs_from_the_hunt_to_its_pull_request_with_every_steps_assertions
    assert f'step {step}: done' in lines, text
E   AssertionError: local run of bug-hunt-and-fix v4 on divide-floor-bug (scripted models acting out its known answer; each agent runs its role's bundled template, as the runtime resolves it)
E       hunter-2 (hunter, hunter@template-8): one bug confirmed by the case's check, its fix written as the plan
E       coordinator-1 waited for hunter-2: news (task.done)
E         the hunter's check of the bug exited non-zero, as it should: 1 error result(s)
E     step hunt: done
E         assert findings.cite_evidence: pass (1 of 1 findings cite a file, a line and their evidence)
E     the coordinator was refused: ['the board refused: the board answered 403: step check takes tasks for hunter, not for plan-reviewer', 'the board refused: the board answered 404: no such task']
E   assert 'step check: done' in ["local run of bug-hunt-and-fix v4 on divide-floor-bug (scripted models acting out its known answer; each agent runs i...p hunt: done', '    assert findings.cite_evidence: pass (1 of 1 findings cite a file, a line and their evidence)', ...]
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_divide_floor_bug_runs_from_the_hunt_to_its_pull_request_with_every_steps_assertions
============================== 1 failed in 3.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_divide_floor_bug_runs_from_the_hunt_to_its_pull_request_with_every_steps_assertions
============================== 1 passed in 9.55s ===============================
```

```
============================== 1 passed in 10.01s ==============================
```

```
============================== 1 passed in 9.95s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a ready plan check takes a task for its planner (the hunter) instead of the plan reviewer, so the reviewer's post at the check is refused and the check never completes).
- **real_path**: it drives the product's own code (conductor.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert f'step {step}: done' in lines, text  (in the test function, for step 'check': local_fake's _check raises FakeRunError, which cli.main returns as a RunError line, after only 'step hunt: done')
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 2f0adac5 at 46489e50f90811404f99f38f46b82e12312cf818 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
