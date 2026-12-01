---
item: 7.207.01
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/gate-c
reviewer: voc-eval/108
sha: ad937b79e
tree: c13450cc72cf681e275a1fb322d37e4681edcb69
---

## Reasons

Tooling only: the change touches no product root. It changes the roadmap gate program (scripts/feature_gate/records.py, scripts/feature_gate/cli.py), its tests (scripts/feature_gate/test/test_cli.py), the CHANGELOG and the versions. It changes how the gate writes its own records back, not what a deployment does, so it is no-behaviour, as 7.162.01, 7.181.01, 7.202.01 and 7.205.01 were.

Agreed, as the change's independent evaluator, on the staged tree above. The staged files are those named, plus the versions' and the stack baseline's hashes; nothing under a product root. What it does, read in the code: `records.sign` replaces only the record's front-matter block and leaves every line after it as it was; `records.restore` writes back the exact text `sign` read. `cmd_review_change` signs with the first, and puts a refused review back with the second. `records.write` is unchanged. So a reviewer's own section, above Reasons or after it, survives either path, byte for byte.
