---
item: 7.184.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/91
sha: 5f460b29c
tree: b3a2c18365ecd89c7227c3855b8becebb375d385
---

## Reasons

A fix of a D5 gap (TENETS.md): a second confirm of a paste wrote a paste file no item named; now a paste is confirmed once (a conditional claim before anything is archived or queued, a 409 naming the first import). The paste dialog's notice for that 409 is the fix's own surface, not a new feature. It carries its regression tests (unit) and a frontend test of the notice.
