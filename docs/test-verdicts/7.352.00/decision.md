---
item: 7.352.00
change: kind feature -> plumbing
proposed_by: voc-mp-g/author
reviewer: 
sha: 
tree: 
---

## Reasons

No behaviour anyone sees changes: no workspace pin form exists before the flip (RESOLVE off), and a deployment pin form has no lookup row, so its submit stores the pin in the deployment's partition exactly as before (pinned by test_a_deployment_pin_forms_submit_stays_the_deployments); the only difference there is one more lookup read. The slice readies the workspace path behind the switch.
