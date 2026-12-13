---
item: 7.590.00
change: exemption e2e live-only b511f1d68545
proposed_by: voc-mp-e/3g3c
reviewer: voc-eval/248
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

Agreed. The reason's digest is b511f1d68545. 7.590.00 (3g3-c slice 3, with its merge fixes) makes the engineering agents act in default once M3's step 7 deploy sets the engineering scope to default's id: the gate, the routes, the heartbeat, MCP and M2's agents step. That happens only on a migrated deployment with `-c engineeringAgents=true`; no dev mock or e2e fixture runs M2, the cut-over or the engineering agents. The reason names the after-the-move rules only: the browser's rule before step 7 (the engineering calls with no workspace, settings and setup with the page's) is its two mock Playwright entries, `workspaces-09` and `workspaces-05`, which I recorded at this train, each red on the web app's `requestScope` break. I checked the frontend's mocks: none sets `engineering_workspace`, so the after-the-move path cannot be driven in a browser. Its 57 pytest and 5 vitest are recorded at this sha, each red at its own assertion. The live check is M3's rehearsal on a staged stack; this gap closes only
with that live verdict or an owner-approved gap (the owner approved 3g3-c's live-only e2e gaps ahead of time,
2026-12-12 13:06 UTC, "where an evaluator finds them live-only").

Pre-judged on 7699e38e3, 0f598de3b, 9bf2da5b5 and 4af849ce8 (voc-lead.md 08:14, 15:52, 18:04 and 18:21); judged at ad1817090, staged tree 87e705c5.
