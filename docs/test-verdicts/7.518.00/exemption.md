---
item: 7.518.00
change: exemption e2e no-user-flow 73dc9c53d44c
proposed_by: voc-mp-j/author
reviewer: voc-eval3/1
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
---

## Reasons

Agreed. The reason's digest is 73dc9c53d44c. Read against its commit (a4ac625fb) and the landing fix: M4's discard is an operator's command (scripts/workspaces/migrate_discard.py and reviewed_run.py), the shared hard delete's request_discard and the delete job's lock per page. The route's delete and cancel answer as before (their tests here), and a discard's job is made only by the operator's command. No deployment the e2e suites run against (the dev mock, the live site) has a cut-over's mark or a migrating default, and none gets one: only an operator's cut-over writes them, which no suite runs. Every rule is held at the unit layer over moto and the script's own boto3 wiring, each red on a break of its own; its live check is the runbook's section 7 rehearsal on a staged stack.
