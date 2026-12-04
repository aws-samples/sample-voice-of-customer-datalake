---
item: 7.284.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/204
sha: 59c4b8712
tree: 4d22fb4e26b9565d88bdd437f626ed52be81cf0e
---

## Reasons

It repairs a flow that could not do what it says: the Tenets flow told its understander to read the approved pack its task carries, and no task carries one (the Mac's b- check of 7.229.00: the agent found no pack). read_pack is the one read the flow already needed; nothing new a person uses.

Agreed. A flow that could not do what it said is repaired: the Tenets flow told its understander to read the approved pack its task carries, and none did. The fix is in deployed code (the board API's `knowledge_packages` and its widened `knowledge` read, the harness's `read_pack` and opening, shipped in the engineering images) and the understander's skill v6. It is the one read the flow already needed, bounded as the board allows, and nothing new a person uses. Each rule is pinned by a test red at its own assertion on its break: no task counted as the draft (the draft's read and listing refused); another connection's package read; any task listed the packages; the listing uncapped; the bytes unbounded; any step taken as the draft; the opening's list missing, or given with no read_pack offered, or of none when the board is unreachable; the pack unfenced; no listing with no package; a refusal answered as no pack; a board failure read as a refusal; the root's path not normalised; the mapper given read_pack; the board client listing another task's packages.
