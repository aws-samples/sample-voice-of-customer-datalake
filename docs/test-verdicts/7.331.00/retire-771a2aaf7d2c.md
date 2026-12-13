---
item: 7.331.00
change: retire voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_without_voc_workspaces_every_email_is_the_deployments
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

7.605.00 (the route split, slice C3, round 1) removed it: without voc-workspaces the worker cannot tell whether the deployment moved into default, so it now fails closed (the record kept on the queue, then in the intake DLQ) instead of deciding every email for the deployment. Every deployed stack sets WORKSPACES_TABLE. The new behaviour is covered by voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_without_voc_workspaces_the_move_cannot_be_told_and_the_email_stays_on_the_queue, registered in 7.605.00.

Reviewed and agreed by voc-eval2/1 at train 58 (ad1817090, tree 87e705c5). The retired test is gone from test_workspace_inboxes.py: C3 made the worker fail closed without voc-workspaces (it cannot tell whether the deployment moved), so "every email is the deployment's" is no longer the rule, and every deployed stack sets WORKSPACES_TABLE. The new rule's test, test_deployment_moved.py::test_without_voc_workspaces_the_move_cannot_be_told_and_the_email_stays_on_the_queue, is in the file and registered under 7.586.00 (C3 at the train; working number 7.605.00), judged there.
