---
item: 7.130.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: b311be402f0f45245786a1ddac67197e2f41e54e
tree: 8b1545ac59c820ca3c856fd110ab83d1152e7af3
---

## Reasons

Tooling only, as 7.111.00 and 7.119.00: a change to the roadmap gate's own program (scripts/feature_gate/): register --replace and the refusal of a bare parametrized pytest name. No product code, route or stored data changes; its tests (scripts/feature_gate/test/test_replace.py) run in the features step.
