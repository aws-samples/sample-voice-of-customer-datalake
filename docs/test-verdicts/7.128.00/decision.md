---
item: 7.128.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: a7c576ec6cf6ef6e7467e90effc1bf237a4e3cae
tree: 58638e28cb1920bdf650eebf82b0fe3adcc72ed4
---

## Reasons

A test fix and nothing else: the route, the limits and the lock are unchanged; the 429 test assumed two calls share a UTC minute under the suite's ticking clock, and now runs at a stopped clock; its regression test forces the :59.9 boundary.
