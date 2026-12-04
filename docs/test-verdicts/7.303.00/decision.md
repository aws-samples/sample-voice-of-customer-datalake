---
item: 7.303.00
change: kind feature -> plumbing
proposed_by: voc-mp-c/author
reviewer: 
sha: 
tree: 
---

## Reasons

No behaviour change on a deployment with the projects' switch off (every deployment unless built with `-c workspacesNative=true`, 7.294.00): RESOLVE is False, so the promote, the copy sources and the copy are the deployment's exactly as before (pinned by test_with_the_seam_off_the_copy_and_promote_are_the_deployments_whatever_the_header). With the switch on, the three routes asked in a workspace act in that workspace instead of 7.294.00's 409 not_per_workspace_yet, the switch's purpose and no new flow, as every earlier route slice behind the seam is plumbing (7.116.00, 7.123.00, 7.295.00, 7.296.00, 7.302.00). The routes and the promote's gate are proven with the seam on in tests.
