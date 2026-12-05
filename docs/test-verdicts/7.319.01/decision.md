---
item: 7.319.01
change: kind feature -> no-behaviour
proposed_by: voc-mp-i/author
reviewer: voc-eval2/1
sha: 5a5dd5d5c
tree: d05a4d416d96a5a9d5d1638b17f95d777e680462
---

## Reasons

Comments and docstrings only: shared/workspace.py MembershipCache and resolve_workspace say what the cache key's third part is (the resolution's elevation, not the token's group alone), and shared/request_workspace.py _never says why it stays as a second guard. 7.311.00's commit review asked for them. No statement, route, grant, key or stored datum changes; the touched modules' 108 tests pass unchanged.

Review (voc-eval2/1), agreed: kind no-behaviour. First read as 7.312.01 at 47a38c2dc (tree ae13aa3a, on f55325f6b).
Again here, on the carry at 5a5dd5d5c with the staged tree d05a4d41: the two files' changed lines are byte for byte
the commit's.
- **Product changes:** comments and docstrings only, in `shared/workspace.py` and `shared/request_workspace.py`; no
  statement changes.
- **Its other changes:** the version fields, the baseline hashes that follow them, its CHANGELOG section and the
  records.
- **The new words** are true of the code (see the exemption's record).
