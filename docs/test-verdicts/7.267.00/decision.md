---
item: 7.267.00
change: kind feature -> plumbing
proposed_by: voc-mp-c/author
reviewer: voc-eval/180
sha: 13c9b42a2
tree: fdadbe2aac63adafedc3db827dd9686863d253fe
---

## Reasons

No behaviour change: Radar's five stores, its scan job (the handler and a brand's scan) and the category gate's reads take their workspace with no default (public ones keyword-only), and every caller names its scope: the Radar API's and the scan's spreads give the same value by name, the rest the deployment's workspace=None as the default gave; no route changes its answer, no stored key changes and who may see what is unchanged. The proof is the keyword guard (red on 4e42b3a02's code, green after) and the stores' tests unchanged in what they assert.

Agreed. Every product change is a signature (a `workspace` default dropped, public ones keyword-only) or a call naming the value it took before: the Radar API's `**_in()` spread (route_kwargs: `{}` outside a workspace, the callee's default None) is now `workspace=_workspace()` (route_scope: None outside one), the scan job's `**({} if workspace is None else ...)` is `workspace=workspace`, the form routes' `scope_for_event` takes its third argument by name, and the brief's, the agents' and the users API's calls spell out the `workspace=None` they took; no key, answer or access rule changes. The guard's three tests are accepted under this item, each red at its own assertion: category_gate's configuration read given a default, the Radar review route's `stored_review` call with no `workspace`, and the same call with a literal `workspace=None` (the ratchet's count). 7.219.00's and 7.224.00's guard tests and 7.122.00's sources audit test are re-recorded on their earlier breaks, each still red. One blind spot, the one the guard's docstring names (a wrapper outside GUARDED that takes `workspace` with a default): `shared.radar_exa_routes.settings_view` keeps `workspace=None` as a default, so the Radar settings route with its `workspace=` dropped reads the deployment's settings and every test stays green. Not this item's claim (its stores are guarded); a follow-up to add radar_exa_routes to GUARDED or drop the default.
