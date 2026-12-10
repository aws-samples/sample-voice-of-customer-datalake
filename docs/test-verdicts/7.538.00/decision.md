---
item: 7.538.00
change: kind feature -> fix
proposed_by: voc-mp-i/author
reviewer: voc-eval3/1
sha: 37139a4a83e6eec2ff176910fd5bbbbb97d55724
tree: 0531b4c53ac919973ba925cff6e893fb645e8f95
---

## Reasons

Decided 2026-12-10: a restarted erasure was a new job with a new re-key secret, so it re-keyed default's copy of a +1 apart from the deployment's (M3 refused delta_gone_unplaced), and a job never resumed kept its secret beside its value_hash with no end. The fix gives the erasure a stable id a restart keeps and moves the secret to a row of its own, keyed by that id, with a 30-day TTL. No route or grant is new; nothing a person sees changes but the job view's erasure_id. The registered tests are its regression tests, red on b00a9ee68; the erasure job runs in voc-retention, which no e2e reaches.
