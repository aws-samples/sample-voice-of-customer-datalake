---
item: 7.420.00
change: exemption unit no-behaviour 0b80d6a4409b
proposed_by: voc-lead/t29
reviewer: voc-eval/248
sha: e1b8b3850
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
---

## Reasons

Agreed. The reason's digest is 0b80d6a4409b. Read against its commit (3ff0b10e3): it adds one test (test_conductor_run_claims_pin.py), its records, the version and the CDK baseline's template hashes, and no product file. Its one test pinned a rule 3g3-r2a (7.470.00) retired on purpose, and its retirement is reviewed (retire-781aa3e8c8cf.md). The rule now in force is pinned by 7.470.00's test_the_conductors_claims_name_the_runs_bound_scope_and_both_gates_check_it, accepted. Nothing of 7.420.00's own is left for a unit test to observe.
