---
item: 7.568.00
change: exemption e2e no-user-flow 2d299a05e4c1
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/248
sha: 6d596ab4b
tree: 81aefddc2f359e2caed25bfa2e0b6791d7440b7c
---

## Reasons

Agreed. The reason's digest is 2d299a05e4c1. 7.568.00 (6d596ab4b) rewrites one unit test, `test_route_split_switch.py`'s seam
backstop test, to the fix its REJECT named: the refusal caught and failed on in the test itself. It changes no production
file under voc-datalake (I checked the commit's file list), so no page, route or answer a person sees changes. The
rewritten test is recorded at 6d596ab4b: on its REJECT record's Break (the backstop refusing before the move) it is red at its
own `pytest.fail`, then green 3/3. Its `feature -> no-behaviour` decision is reviewed too.

Judged on voc-lead's train 52 at 6d596ab4b, in a scratch tree made equal to that commit.
