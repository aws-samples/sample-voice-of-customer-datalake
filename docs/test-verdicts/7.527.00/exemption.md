---
item: 7.527.00
change: exemption e2e no-user-flow 962a2ee81089
proposed_by: voc-lead
reviewer: voc-eval/248
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
---

## Reasons

Agreed. The reason's digest is 962a2ee81089. What changes is the operator's discard script, the delete job, its needs-operator alarm and three new delete refusals in the web app's table (workspaceRefusals.ts: deleteMarkedDefaultKept, deleteMarkUnreadable, deleteStillMigrating, nine locales). The three answer only while M3-4's cut-over mark stands, its record is unreadable, or default is still migrating, which no deployment holds and the dev mock cannot (as for 7.519.00), so no page or flow reaches them today. The rest is held by its accepted unit tests. The lockstep test the reason cites is not registered under the item; its registration is asked as a follow-up.
