---
item: 7.178.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/75
sha: e8eea1933
tree: 2db1fdb85ef6590970ce1972e62751f00c3e6c3d
---

## Reasons

A bug fixed in an erasure's review list (TENETS.md D5): a raw copy an erased item points at, under its own scope's raw root but outside the whole-file folders, and not the item's own archive (named after another item, a versioned copy of another stem, the copy of an item with no source_id), was neither deleted nor listed, so the erasure kept a copy and said nothing of it. retention.whole_upload_key now returns any such key, so it is kept and listed; nothing new is deleted. Its proof is regression tests on the real erasure job, red before (kept and listed nowhere).
