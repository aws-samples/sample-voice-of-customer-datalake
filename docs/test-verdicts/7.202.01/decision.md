---
item: 7.202.01
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/gate-a
reviewer: voc-eval/106
sha: c4e6dc5f5
tree: ec0752ec69e20a3b0e0b605216ad6b5100c32a1a
---

## Reasons

Tooling only: the change touches no product root. It changes the roadmap gate program (scripts/feature_gate/: checks.py, cli.py, gitio.py, ratchet.py, records.py, registry.py, report.py, verdict.py), its tests (scripts/feature_gate/test/), docs/feature-tests/README.md, the CHANGELOG and the versions. It changes what the gate accepts, not what a deployment does, so it is no-behaviour, as 7.162.01 and 7.181.01 were.

Agreed, as the change's independent evaluator, on the staged tree above. The staged files are those listed and the versions' and stack baseline's hashes; nothing under voc-datalake/lambda, frontend/src, lib or the operator scripts. What the change does, read in the code: a passing live verdict (live-verdict.md) closes the e2e layer, and only that layer, of an item whose live-only exemption of the e2e layer or all has a review that holds (ratchet._live_closes). Its record must hold: the exemption's own change words, a 40-hex commit of this repository, a real UTC time, evidence git holds in its index as a regular file, and result `pass` (records.live_problems, checks.live_verdict_problems). Without one, live-only closes nothing, as before.
