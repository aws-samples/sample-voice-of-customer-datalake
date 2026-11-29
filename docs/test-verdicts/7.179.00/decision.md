---
item: 7.179.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/76
sha: 9030a080d
tree: ce5f4de57aa2c98d541b684604dcf376e165ebe6
---

## Reasons

A bug fixed in an erasure's review list (TENETS.md D5): a row seen again in another whole file left that file named by no item (a re-upload's file dropped with the skipped duplicate, on all three skip paths; a CSV correction overwriting the earlier file's URI), so an erasure of the item never listed it. Each such file now joins the item's also_in_files (one conditional write; the correction's own update); past a cap of 20 the item is marked and its erasure lists its scope's upload folders; the erasure lists every linked file, and only the deployment's whole-source erasure of the source deletes a linked CSV / JSON upload, as it did the first. Its proof is regression tests through the processor's record_handler and the erasure job, red before.
