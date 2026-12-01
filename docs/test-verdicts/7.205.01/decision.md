---
item: 7.205.01
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/gate-b
reviewer: voc-eval/107
sha: 6f7c469d0
tree: 9db7f216a53ae330419241b1051c013081c095f4
---

## Reasons

Tooling only: the change touches no product root. It changes the roadmap gate program (scripts/feature_gate/: checks.py, cli.py, items.py, records.py), its tests (scripts/feature_gate/test/), docs/feature-tests/README.md, the CHANGELOG and the versions. It changes what the gate accepts, not what a deployment does, so it is no-behaviour, as 7.162.01, 7.181.01 and 7.202.01 were.

Agreed, as the change's independent evaluator. The gate patch's diff touches only scripts/feature_gate/ and docs/feature-tests/README.md. The tree above also stages voc-mp-q's 7.204.00 and 7.205.00 product changes, but those are their own items, reviewed on their own. What this patch does, read in the code:
- a rejection's `at` is held to a sha's form only;
- a live verdict's `recorded_by` may not share a root with the exemption's proposer;
- the deployed sha must hold the item's release, its own CHANGELOG.md heading the version outside a code fence (`checks._release_problems`, `items.heads`);
- the run id is matched as a whole id (`names_run`);
- an evidence file that cannot be read is a problem, not a crash.
None of it changes what a deployment does.
