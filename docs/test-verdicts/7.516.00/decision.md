---
item: 7.516.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval3/1
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
---

## Reasons

It fixes 7.510.00's bare ValueError in the plugins step's delta (voc-lead's deferred finding): the step now stops by its own named refusal; nothing new a person or an operator can do, and no behaviour changes for any record the migration writes.
