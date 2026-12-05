---
item: 7.337.01
change: exemption all no-behaviour 1335dcfe87c4
proposed_by: voc-mp-i/author
reviewer: voc-eval3/1
sha: d6014ac1db95b423a937f9ab027df7eebd3eca83
tree: 9607ab2b454130861ddb57d4c76f9f1696d9e026
---

## Reasons

Agreed. The reason's digest is 1335dcfe87c4. Against its parent (d6014ac1d), the commit's only product change is a
rename in `shared/workspace.py`: `MembershipCache.get`'s and `put`'s third parameter, `invalidate`'s loop variable,
`resolve_workspace`'s local holding `elevate and is_platform_admin(event) and not delegated`, and `_load`'s parameter
that takes it are named `elevation_candidate` (they were `platform_admin`). The values, their order and every
expression that uses them are unchanged. Every production caller passes the value by position: a search of the
commit's tree finds no call naming the old keyword (`get(`, `put(` or `_load(` with `platform_admin=`), so no call
can fail on the new name. The two test lines that named it by keyword follow it, their assertions unchanged.

Its other changes are the version fields, the CDK baseline's template hashes that follow them, its CHANGELOG section,
the registry entry and the decision record. No observable behaviour changes, so no test can pin it, and the item's one
review is this exemption.
