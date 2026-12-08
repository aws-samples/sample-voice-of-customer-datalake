---
item: 7.420.00
change: retire voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py::test_the_conductors_pin_calls_name_no_workspace_while_runs_carry_none
proposed_by: voc-lead/t29
reviewer: voc-eval3/1
sha: e1b8b385074cb7dcba9d781425eedd348c981d4d
tree: 43c817834b63e3e23f62b0427c0bca5eabbff28a
---

## Reasons

3g3-r2a (7.470.00) gives a run its workspace (the engineering scope's), so the conductor's pin calls now name the run's bound scope: the test pinned 'runs carry none', a rule gone on purpose. test_the_conductors_claims_name_the_runs_bound_scope_and_both_gates_check_it (7.470.00) pins the new one.
