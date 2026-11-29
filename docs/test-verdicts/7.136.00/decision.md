---
item: 7.136.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 15c51a36e80edee54dd7ad000c2084f342d1ff0b
tree: f0e05a15e907bcb8be0d106748cc8f557e48ee9a
---

## Reasons

Tooling only, as 7.111.00, 7.119.00 and 7.134.00 (landing as 7.130.00): a change to the roadmap gate's own program (scripts/feature_gate/). register refuses a case id on a test that is not parametrized, and register --replace records who replaced an entry and what. No product code, route or stored data changes; its tests (scripts/feature_gate/test/test_replace.py) run in the features step.
