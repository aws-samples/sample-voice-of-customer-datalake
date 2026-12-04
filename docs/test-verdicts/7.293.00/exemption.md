---
item: 7.293.00
change: exemption e2e no-user-flow 9c8f2d02dded
proposed_by: voc-mp-d/author
reviewer: voc-eval/218
sha: 3682cac03
tree: 58847d324ffd986b886aa133580ef8623e742835
---

## Reasons

Agreed. The reason's digest is 9c8f2d02dded. The item is the migration's dry run, an operator script run with the
operator's own credentials (scripts/workspaces/migrate_default.py, as S0's switch_projects.py is): no route, page or
tool reaches it, and nothing a person does in the app runs it, so no browser test can. It writes nothing but its own
report. Its path end to end is pinned below the browser: the main tests over moto tables with every family table, a
DynamoDB session refusing any write and S0's check driven to its write step as a dry run, and the families' tests,
each red at its own assertion on its rule's break (a key's head shown whatever it is; a run's row in its agent's
partition without its form; a sort key form winning over a longer partition form; a form's owner attribute never read;
precondition 2 passing whatever blocked families hold; a page cap counted as no rows; a table read one page past its
cap; a family with two kinds; a moved family kept; an existing report keeping its mode; a settings kind with no form).
