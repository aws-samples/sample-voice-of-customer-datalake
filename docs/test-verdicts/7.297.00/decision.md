---
item: 7.297.00
change: kind feature -> plumbing
proposed_by: voc-mp-g/author
reviewer: 
sha: 
tree: 
---

## Reasons

With the projects' switch off, no behaviour anyone sees changes (with it on, these routes serve the workspace's rows instead of 7.294.00's 409, the switch's purpose): the projects seam's RESOLVE is off on every deployment not built with -c workspacesNative=true (7.294.00), so every pin route acts on the deployment's pins exactly as before, whatever X-Workspace-Id says (pinned by test_with_the_seam_off_the_pins_are_the_deployments_whatever_the_header). The slice threads the request's scope into the pin routes and gives the pin store a required workspace keyword: code readied behind the switch, the same kind as 3h-S8's parts.
