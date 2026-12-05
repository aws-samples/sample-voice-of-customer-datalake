---
item: 7.319.01
change: exemption all no-behaviour b365159eb738
proposed_by: voc-mp-i/author
reviewer: voc-eval2/1
sha: 5a5dd5d5c
tree: d05a4d416d96a5a9d5d1638b17f95d777e680462
---

## Reasons

Agreed. The reason's digest is b365159eb738. Against its parent (f55325f6b; carried onto 5a5dd5d5c), the commit's only product changes are comments
and docstrings:
- `shared/workspace.py`: the `MembershipCache` docstring and the comment in `resolve_workspace`;
- `shared/request_workspace.py`: `_never`'s docstring.

Its other changes are the version fields, the CDK baseline's template hashes that follow them, its CHANGELOG section,
the registry and this record. No statement changes, so no test can pin it, and the item's one review is this
exemption. The new words are also true of the code:
- the cache key's third part is `elevate and is_platform_admin(event) and not delegated`, an elevation candidate,
  not the token's group alone;
- `_never` is passed as the confirm function only when `elevate` is False, where `platform_admin` is already False, so
  it runs only if that guard is broken, and then it still refuses.
