---
item: 7.521.00
change: exemption e2e no-user-flow bc284b04bfcc
proposed_by: voc-mp-h
reviewer: voc-eval/248
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
---

## Reasons

Agreed. The reason's digest is bc284b04bfcc. What changes is only the copy steps' row page in the operator's migration script, run by hand from a checkout before writes open: each page renews its hold before its first write and its checkpoint. No lambda imports the script, and the commit's frontend lines are the version. The rule is held by its 7 accepted unit tests, run against moto's tables with the lock taken over for real.
