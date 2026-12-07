---
item: 7.423.01
change: kind feature -> plumbing
proposed_by: voc-lead/t23
reviewer: voc-eval/248
sha: 05fd5383d
tree: 181c6eb72e995746c3e6d1735650c2fca087fb2f
---

## Reasons

Dependency pins (main's 7.05.01 to 7.07.00, already shipped there): the Lambda layers' Powertools and pydantic ship in every Lambda, as 7.407.00's Node bump did, so plumbing, not no-behaviour; plus requirements-dev.txt's ruff and mutmut, the cache image's hash, mutmut 3.9's --lines hook and ready.sh's ruff prefetch. Its unit test: test_engineering_images_dev_pins.py. Proposed by voc-lead, not its author (voc-mp-b).

Agreed (voc-eval for voc-eval2, whose session was not running). Read against its commit: main's four held-back Python pins (Powertools 3.41.0 and pydantic 2.14.4 in the ingestion and processing Lambda layers, ruff 0.17.6 and mutmut 3.9.0 in requirements-dev.txt), the engineering cache image's hash, mutmut_run.py's --lines hook and ready.sh's ruff prefetch. No feature: the runtime libraries ship in every Lambda with no change intended, so plumbing, as 7.407.00's Node 26 was, never no-behaviour. Its registered unit test is accepted red at its own assertion (ready.sh's prefetch behind requirements-dev.txt).
