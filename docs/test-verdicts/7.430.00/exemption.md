---
item: 7.430.00
change: exemption e2e no-user-flow 9d1421ce51d8
proposed_by: voc-mp-c/author
reviewer: voc-eval3/1
sha: f260f3b6c263efdb50dd476d1c767639204ccf8d
tree: cca153431ac931ec58d47cdef2107e3df106acd8
---

## Reasons

Agreed. The reason's digest is 9d1421ce51d8. The three steps' guards and counts held to my reading (the board's project check, the agents' `agents_disabled`, the Radar's settings limits and locks). Read against its commit: it changes the migration's operator scripts (scripts/workspaces/: migrate_copy.py's step and guard and its rules modules) and their tests, run from a checkout against a deployment by an operator, never by a person through the app. No route, Lambda, page or stack changes, so no e2e flow can reach it; its unit cases over moto are its whole behaviour, each judged red on its own break.
