---
item: 7.535.00
change: exemption e2e no-user-flow 6b90b969fca5
proposed_by: voc-mp-g/author
reviewer: voc-eval3/1
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
---

## Reasons

Agreed. The reason's digest is 6b90b969fca5. Read against b00a9ee68: the change is inside voc-retention's erasure job (a +1's re-key under the job's own secret, its tombstone create-only, the secret dropped by every write that ends the job) and M2's and M3's feature-boards step, an operator's script; the one view it touches, the erasure job's, only leaves the secret out (its allowlist). No page, control or flow changes. Every rule is held at the unit layer over moto, the re-key through the job's handler, each red on a break of its own (23 of 23).
