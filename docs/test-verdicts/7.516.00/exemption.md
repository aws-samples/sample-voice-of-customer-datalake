---
item: 7.516.00
change: exemption e2e no-user-flow 259e0bdd3269
proposed_by: voc-mp-c/author
reviewer: voc-eval3/1
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
---

## Reasons

Agreed. The reason's digest is 259e0bdd3269. Read against its commit (03ee5260a): one guard in M3's plugins step (scripts/workspaces/migrate_copy.py _judge_plugins), an operator's migration script; no route, page or flow changes. Its three tests run the step over moto through the store's real wiring: the two refusals red on a quiet break of the guard (and failing on the bug itself with the fix reverted), the guard outside the delta red on a break of its own.
