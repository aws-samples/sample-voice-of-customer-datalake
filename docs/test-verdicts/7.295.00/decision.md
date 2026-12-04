---
item: 7.295.00
change: kind feature -> plumbing
proposed_by: voc-mp-h/author
reviewer: 
sha: 
tree: 
---

## Reasons

No behaviour change on a deployment with the projects' switch off (every deployment unless built with `-c workspacesNative=true`, 7.294.00): RESOLVE is False, so every voice session is the deployment's exactly as before. With the switch on, the nine voice routes asked in a workspace serve that workspace's rows instead of 7.294.00's 409 not_per_workspace_yet, the switch's purpose; the routes, stores and transcript job are made ready for a workspace and proven with the seam on in tests, as the other 3h slices (7.237.00, 7.227.00) that seeded plumbing.
