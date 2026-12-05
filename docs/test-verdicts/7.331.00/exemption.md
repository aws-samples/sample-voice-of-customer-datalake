---
item: 7.331.00
change: exemption e2e no-user-flow add812a77873
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: c92ac348a
tree: f9877e613d9b0839a347874122bdcdf655a64535
---

## Reasons

Agreed. The reason's digest is add812a77873. E2 is the email intake worker's routing, with no page. Before the flip no
email reaches a workspace, because no claim can be written until E1's routes resolve one behind the seam. The
deployment's mail is decided as before: alias, unclaimed local part, no recipient at the domain, or no
voc-workspaces at all, each pinned below the browser. The worker's own path runs through `process_email` in moto: 20
registered worker tests and 5 for the routing and the settings' rule, each red at its own assertion on its rule's
break, and the IAM by the CDK test. A workspace's mail end to end belongs to the flip's live pass, after E3.
