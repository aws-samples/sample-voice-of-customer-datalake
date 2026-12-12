---
item: 7.578.00
change: exemption e2e live-only 676206b9e7f2
proposed_by: voc-mp-e/3g3c
reviewer: voc-eval/248
sha: 0cee5f603
tree: 2dbe9b42f5ba5ab2a27cd0eecf40c5d7b059cf1b
---

## Reasons

Agreed. The reason's digest is 676206b9e7f2. 7.578.00 (3g3-c slice 2a) makes the engineering board API and the broker refuse
their writes under M3's freeze row or after a real cut-over's mark, and M1 count a live engineering run. Both services run
only with `-c engineeringAgents=true`, called by AgentCore sessions over IAM-auth function URLs, never by a browser. I
checked the frontend's mocks and e2e specs: the dev mock has only the move's 409 helper (slice E) and writes no freeze
row, and nothing reaches the board API or the broker. So no browser flow reaches the change. The live check is M3's
rehearsal on a staged stack; this gap closes only with that live verdict or an owner-approved gap (the owner approved
3g3-c's live-only e2e gaps ahead of time, 2026-12-12 13:06 UTC, "where an evaluator finds them live-only"). Below the
browser, its 17 pytest and 3 CDK vitest are recorded at 0cee5f603, each red at its own assertion.

Pre-judged on 34f520f7f (voc-lead.md 17:21); judged at 0cee5f603.
