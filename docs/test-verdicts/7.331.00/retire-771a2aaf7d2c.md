---
item: 7.331.00
change: retire voc-datalake/lambda/email_intake/test/test_workspace_inboxes.py::test_without_voc_workspaces_every_email_is_the_deployments
proposed_by: voc-mp-d/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.605.00 (the route split, slice C3, round 1) removed it: without voc-workspaces the worker cannot tell whether the deployment moved into default, so it now fails closed (the record kept on the queue, then in the intake DLQ) instead of deciding every email for the deployment. Every deployed stack sets WORKSPACES_TABLE. The new behaviour is covered by voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_without_voc_workspaces_the_move_cannot_be_told_and_the_email_stays_on_the_queue, registered in 7.605.00.
