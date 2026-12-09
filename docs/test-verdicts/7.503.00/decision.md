---
item: 7.503.00
change: kind feature -> plumbing
proposed_by: voc-mp-h/author
reviewer: voc-eval3/1
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
---

## Reasons

7.503.00 (voc-mp-h's 7.531.00) makes each page of a migration walk read default's META again under its hold, a defence in depth: today only the mark opens default, under a fresh hold of the lock, so the stale-page case it closes cannot happen yet (its CHANGELOG). No behaviour a person or the operator sees changes today; its 12 unit tests pin the per-page check against the moment it would. Re-proposed by voc-lead at train 34's carry, under voc-mp-h's author session, in place of 'feature -> fix' (the review's should-fix: a fix of a bug that cannot happen today).
