---
item: 7.391.00
change: kind feature -> fix
proposed_by: voc-mp-e/author
reviewer: 
sha: 
tree: 
---

## Reasons

A fix only: the migration's dry run (M1, scripts/workspaces/migrate_default.py) refused precondition 3 with a false reason, all of S12a unbuilt ('S12a's code is not in the release (the projects' seam, RESOLVE, is still off)'), seen on b-'s 01:19 run of 7.350.00, though S12a's server switch, its record, the 409 and the web app's first run are in the release (7.294.00 to 7.326.00) and b- runs with the switch on. It now judges those built parts from the checkout it runs from (s12a: the projects' switch and its CDK aspect, the 409 workspace_required, GET /me/workspaces' workspaces_required and the web app's reader, the switch's deployed record), refusing naming the first piece missing, and keeps the unbuilt agent part declared by name (s12a_agents: agents/principal.py call names no workspace), so M1 still refuses precondition 3 and never claims all of S12a. An operator script only: no route, page, setting, grant or resource, nothing read from AWS. Each behaviour is pinned by a unit test red on the base at its own assertion (registered with this item).
