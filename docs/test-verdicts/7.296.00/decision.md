---
item: 7.296.00
change: kind feature -> plumbing
proposed_by: voc-mp-h/author
reviewer: voc-eval/223
sha: 380fd6a6a
tree: 9dad324fc0f0935c00dfe6a30821119171b94b8d
---

## Reasons

No behaviour change on a deployment with the projects' switch off (every deployment unless built with `-c workspacesNative=true`, 7.294.00): RESOLVE is False, so every Validate step is the deployment's exactly as before. With the switch on, the six Validate routes asked in a workspace serve that workspace's rows instead of 7.294.00's 409 not_per_workspace_yet, the switch's purpose. The routes, stores and jobs are proven with the seam on in tests, as 7.295.00, 7.237.00 and 7.227.00.

Agreed, as the record now reads. With the switch off nothing a person does changes; with it on, the Validate routes serve the workspace's rows where 7.294.00 answered its 409, the switch's own purpose and no new flow, as every earlier route slice behind the seam is plumbing. Pinned by the registered tests, each red at its own assertion on its rule's break: a named PRD no longer looked up (another workspace's then taken); a block naming a pin form read rather than refused by name; the extracted criteria saved to the deployment's block; the caller's category scope read against the deployment's settings.
