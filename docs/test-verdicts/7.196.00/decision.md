---
item: 7.196.00
change: kind feature -> plumbing
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: e47b74861
tree: aa1cb7fd51fd98c0428bf6f0d1922a75d80aa24d
---

## Reasons

7.153.00 is the third part of slice 3h-S8 of docs/multi-workspace.md's project plan: a document's persona review and Revise from comments take the request's and the job's workspace behind the seam, whose RESOLVE is off in every deployment until the flip (3h-S12), so nothing a person does or sees changes. As 7.103.00, 7.106.00 and 7.145.00, the e2e layer comes with the flip. Its proof is test_document_assists_workspace.py with the seam on and off, 14 of its 22 cases red on 7.145.00's code; the seam-off cases pin production unchanged.
