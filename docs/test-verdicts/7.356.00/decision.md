---
item: 7.356.00
change: kind feature -> plumbing
proposed_by: voc-mp-g/author
reviewer: voc-eval3/1
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
---

## Reasons

No behaviour anyone sees changes before the flip: no route writes a workspace prototype (RESOLVE off), so the new behaviours serve nothing and no workspace URL is signed in production; the deployment's prototypes keep their behaviours and CSP (pinned by the deployment cases of prototype-csp.test.ts and core-cdn-drafts.test.ts).
