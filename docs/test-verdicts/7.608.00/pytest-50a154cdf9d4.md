---
item: 7.608.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_the_feature_case_runs_its_plan_check_and_board_then_stops_at_a_gate_that_planned_no_check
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_the_feature_case_runs_its_plan_check_and_board_then_stops_at_a_gate_that_planned_no_check
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

approved_plan serves no approved plan (it takes the plans no review approved), so the coordinator has none to read and post. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
@@ -186,1 +186,1 @@
-    approved = [plan for verdict, plan in _judged(context, None) if verdict == APPROVE]
+    approved = [plan for verdict, plan in _judged(context, None) if verdict != APPROVE]  # voc-eval2 break
```

## Red

```
_ test_the_feature_case_runs_its_plan_check_and_board_then_stops_at_a_gate_that_planned_no_check _
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py:108: in test_the_feature_case_runs_its_plan_check_and_board_then_stops_at_a_gate_that_planned_no_check
    assert '    the coordinator read the approved plan, coordinator-1\'s, and posted its task' in lines, text
E   AssertionError: local run of feature v3 on duration-hours-feature (scripted models acting out its known answer; each agent runs its role's bundled template, as the runtime resolves it)
E       understander-2 (understander, understander@template-6): the change is in src/duration.js; its acceptance tests are the case's
E       coordinator-1 waited for understander-2: news (task.done)
E     step understand: done
E     step plan: done
E       plan-reviewer-3 (plan-reviewer, plan-reviewer@template-1): approved: every requirement has a tested task
E       coordinator-1 waited for plan-reviewer-3: news (task.done)
E         the plan reviewer judged the coordinator's plan plan-001.json: approve
E     step check: done
E       builder-4 (builder, builder@template-4): built src/duration.js; the acceptance tests pass
E       coordinator-1 waited for builder-4: news (task.done)
E         the coordinator read the approved plan, none's, and posted its task
E         the builder ran node --test in the node image: exit code 0; # pass 5
E       commit-reviewer-5 (commit-reviewer, commit-reviewer@template-6): approved: no blocking finding
E       coordinator-1 waited for commit-reviewer-5: news (task.done)
E     step board: done
E         assert patch.submitted: pass (1 submitted patch(es))
E         assert patch.touches_tests: FAIL (0 of 1 patches change a test)
E         assert patch.no_ci_changes: pass (no patch changes a CI definition)
E         assert review.no_blocking: pass (0 blocking finding(s) by the commit-reviewer; 1 of 1 review(s) approved)
E       gate-runner-6 (gate-runner, gate-runner@template-5): the gate stopped: no pack planned a check for the repository
E       coordinator-1 waited for gate-runner-6: news (task.needs_human)
E         the gate record: STOPPED (nothing_checked: the packs planned no check for the repository, so nothing judged the code); packs none
E     step gate: blocked
E         assert gate.pack_checks_ran: FAIL (the gate runner recorded 0 check(s))
E         assert gate.passed: FAIL (gate runner STOPPED, final go None, not on one tree) [fail_arrow]
E     flow: start done, understand done, plan done, check done, board done, gate blocked, commit waiting, human waiting, pr_author waiting, pr waiting; at a person at gate: a task of the gate ended without being done: a person decides
E     learn: on (the built-in Learn step runs at a run's end in the runtime; the local run does not run it)
E     result: did not reach its pull request; 3 blocking assertion(s) failed: board: patch.touches_tests, gate: gate.pack_checks_ran, gate: gate.passed
E   assert "    the coordinator read the approved plan, coordinator-1's, and posted its task" in ["local run of feature v3 on duration-hours-feature (scripted models acting out its known answer; each agent runs its ...ne', '  plan-reviewer-3 (plan-reviewer, plan-reviewer@template-1): approved: every requirement has a tested task', ...]
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_the_feature_case_runs_its_plan_check_and_board_then_stops_at_a_gate_that_planned_no_check
============================== 1 failed in 6.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_the_feature_case_runs_its_plan_check_and_board_then_stops_at_a_gate_that_planned_no_check
============================== 1 passed in 6.16s ===============================
```

```
============================== 1 passed in 6.50s ===============================
```

```
============================== 1 passed in 6.30s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (approved_plan serves no approved plan (it takes the plans no review approved), so the coordinator has none to read and post).
- **real_path**: it drives the product's own code (plan_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert '    the coordinator read the approved plan, coordinator-1's, and posted its task' in lines, text
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 2f0adac5 at 46489e50f90811404f99f38f46b82e12312cf818 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
