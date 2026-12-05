---
item: 7.307.00
change: exemption e2e no-user-flow 29825d8b74c7
proposed_by: voc-mp-d/author
reviewer: voc-eval/226
sha: 1af767042
tree: 18d7918d38b858299ac6e158f9285b1c31f65f2b
---

## Reasons

Agreed. The reason's digest is 29825d8b74c7. The item is the migration's dry run, an operator script run with the
operator's own credentials (scripts/workspaces/migrate_default.py and its readers, as S0's switch_projects.py is): no route, page or
tool reaches it, and nothing a person does in the app runs it, so no browser test can. It writes nothing but its own
report. Its path end to end is pinned below the browser: the main tests over moto tables with every family table, stubbed
clients whose every call is a read (held to the read calls) and a DynamoDB session refusing any write, and the readers'
own tests, each red at its own assertion on its rule's break (recorded beside this record, under this item).
