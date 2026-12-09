---
item: 7.490.00
change: exemption e2e no-user-flow 1b2a026b6f9b
proposed_by: voc-mp-h
reviewer: voc-eval3/1
sha: 418943abe41baf53e2009c5e060f9aa5ea1e2d12
tree: 1dfa638498d0800f6fb9442287ce94c6e669bf9c
---

## Reasons

Agreed. The reason's digest is 1b2a026b6f9b. Read against its commit: M3's delta pass rerun keeping what its earlier attempts recorded putting, in an operator's migration script run by hand under the cut-over's freeze; no page runs it and no route changes. No deployment the e2e suites run against has a freeze, so no browser flow reaches it; each regression test is red with the fix reverted.
