---
item: 7.336.00
change: kind feature -> plumbing
proposed_by: voc-mp-h/author
reviewer: voc-eval/231
sha: 29c662199
tree: 2ae020b581597f70d5f364f58e975c67e74fa81d
---

## Reasons

No production behaviour change: no producer in a workspace may stamp a Radar brand until R3 (the scrapers, connectors, uploads and source profiles still refuse one), so no workspace message reaches the new path; the processor and the Radar store are made ready and proven in tests, the deployment's path unchanged.

Agreed. A workspace's stamped review reaches the new path only from a producer that names a Radar brand in a workspace, and every producer still refuses one until R3 (`refuse_radar_brand`, unchanged); R1 kept the path behind the processor's switch, off, and R2 (7.337.00) turns it on only with retention reaching the reviews. Its five registered tests are each red at their own assertion on their rule's break (the review's month key, an unknown key refused, every partition named first, the workspace's own version bumped, the switch's refusal held to a workspace's message), and the deployment's Radar path is unchanged.
