---
item: 7.519.00
change: exemption e2e no-user-flow 6a755b51a3fb
proposed_by: voc-mp-j/author
reviewer: voc-eval3/1
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
---

## Reasons

Agreed. The reason's digest is 6a755b51a3fb. Read against its commit (a4ac625fb): the workspace delete route's refusal of default while M3-4's mark names it and M4's cleanup has not ended (shared/workspace_deletes.py). No deployment the e2e suites run against (the dev mock, the live site) has a cut-over's mark or a migrating default, and none gets one: only an operator's cut-over writes them, which no suite runs. The dialog's error path that would show the 409's text is the existing one, unchanged; the route tests pin the 409, its text and that nothing is written, each red on a break of its own.
