---
item: 7.337.01
change: kind feature -> no-behaviour
proposed_by: voc-mp-i/author
reviewer: voc-eval3/1
sha: d6014ac1db95b423a937f9ab027df7eebd3eca83
tree: 9607ab2b454130861ddb57d4c76f9f1696d9e026
---

## Reasons

A rename only: shared/workspace.py MembershipCache.get, put and invalidate call their key's third part elevation_candidate (it was platform_admin), and resolve_workspace's local of the same value and _load's parameter that takes it take the same name; every production call passes it by position and none changes; two test lines that passed it by keyword follow. 7.319.01's commit review left it for a code release. The touched modules' 136 tests pass unchanged in what they assert.
