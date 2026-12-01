---
item: 7.208.01
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/gate-d
reviewer: voc-eval/109
sha: f2a773310
tree: 4ae571fb20247a0546ec226e5ff5757d0ddb1e5b
---

## Reasons

Tooling only: the change touches no product root. It changes the roadmap gate program (scripts/feature_gate/: checks.py, cli.py, ratchet.py, records.py, report.py), its tests (scripts/feature_gate/test/), docs/feature-tests/README.md, the CHANGELOG and the versions. It changes what the gate accepts, not what a deployment does, so it is no-behaviour, as the earlier gate patches were.

Agreed, as the change's independent evaluator, on the settled tree above (after the three reviewers' should-fixes). The staged files are those named, plus the versions' and the stack baseline's hashes; nothing under a product root. What it does, read in the code: a reviewed owner-gap.md closes the e2e layer, and only that one, of an item whose live-only exemption of the e2e layer or all has a review that holds. It uses the same ratchet path a live verdict does. The record must hold:
- the exemption's words, layer `e2e`, reasons that quote the owner;
- a reviewer sharing no root with its proposer, and neither of its sessions sharing a root with the exemption's proposer;
- an approval time not in the future and at most 14 days old, at the gate's clock;
- a sha HEAD descends from.
It ends when the item's live verdict holds (a remaining record is then a problem) or when it expires, and it never touches the allowed list.
