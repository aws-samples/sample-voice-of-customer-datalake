---
item: 7.219.01
change: kind feature -> no-behaviour
proposed_by: voc-mp-d/author
reviewer: voc-eval/126
sha: 8edf185d5
tree: 9ecab449e53355a93e22e9dfc997c2de32c35358
---

## Reasons

7.217.01 is tooling only, with no product change: the ruff gate reaches the engineering images' Python (kb.py and harness.py pass unchanged), the dependency audit's header and one test title describe its targets, and the CHANGELOG completes 7.207.00's keyword list (passwd). No route, view, job or stored data changes, so the kind is no-behaviour, with an all-layer exemption, as 7.215.01.

Agreed. The staged change is 06f71d406's tooling, apart from the release number (7.217.01 renumbered to 7.219.01 in ruff.toml's comment, and the version). It covers the ruff step in scripts/validate.sh and lint:python in the root package.json, both now over templates/orchestration/images, which voc-lead restored at the carry; ruff.toml's py311 target for that folder; dependency-audit.mjs's header and one test title; .kiro's tech.md; and the CHANGELOG. The rest is the six version files and the baseline's four template hashes. Nothing under a product root changes, and the images' own code is untouched: only the lint's reach and its settings.
