---
item: 7.241.00
change: kind feature -> fix
proposed_by: voc-mp-d/author
reviewer: voc-eval/149
sha: acd4c5135
tree: 3f04835e71f07cef9c103276f687ca5c643d6433
---

## Reasons

A bug fix: a platform admin who is also a member of a workspace had their reading written as platform-admin entry audit rows, one per membership cache fill (a live check: 15 rows in 5 minutes). The audit row is now written only when an access needs more than the member's role; access itself is unchanged. The registered tests are its regression tests.

Agreed. A member platform admin's reading wrote an audit row at every cache fill, a wrong result seen live, and the release writes one only when an access needs more than the member's role; who may reach what is unchanged. Each registered test is red at its own assertion on a one-rule break of the resolver, project_access or a route (the member's entry audited, the non-member's not, a failed audit letting the access go on, an elevation used unaudited, a route comparing the role itself).
