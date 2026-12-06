---
item: 7.353.00
change: kind feature -> plumbing
proposed_by: voc-mp-g/author
reviewer: voc-eval3/1
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
---

## Reasons

No behaviour anyone sees changes before the flip or the default workspace's migration: no route writes a workspace pin (RESOLVE off), so the new export entity is empty and the erasure's new export closing is never reached (it runs only for a workspace's pin whose reply names the address). The deployment's exports and pins are untouched; every export sends one more Query. The slice readies the workspace path behind the switch.
