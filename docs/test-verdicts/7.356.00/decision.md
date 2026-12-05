---
item: 7.356.00
change: kind feature -> plumbing
proposed_by: voc-mp-g/author
reviewer: 
sha: 
tree: 
---

## Reasons

No behaviour anyone sees changes before the flip: no route writes a workspace prototype (RESOLVE off), so the new behaviours serve nothing and no workspace URL is signed in production; the deployment's prototypes keep their behaviours and CSP (pinned by the deployment cases of prototype-csp.test.ts and core-cdn-drafts.test.ts).
