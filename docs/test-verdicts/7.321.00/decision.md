---
item: 7.321.00
change: kind feature -> plumbing
proposed_by: voc-mp-i/author
reviewer: 
sha: 
tree: 
---

## Reasons

Behind the projects' switch (off by default; RESOLVE): with it off no route, row, parameter or answer changes. With it on, a workspace admin's existing tokens route (PUT /settings/design-system/integrations) keeps the workspace's own Figma and GitHub tokens in its credentials parameter, its design system's integrations status and its references' reads use them, and a Figma reference is added and refreshed there, all through the same routes and page the deployment uses; the unit and CDK cases pin it (six registered: five pytest, one vitest; beside them the slice's other new and changed cases in the same files, listed in the CHANGELOG). As 7.313.00 and 7.335.00, plumbing.
