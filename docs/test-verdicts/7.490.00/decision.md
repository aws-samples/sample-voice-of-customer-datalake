---
item: 7.490.00
change: kind feature -> fix
proposed_by: voc-mp-h
reviewer: voc-eval3/1
sha: 418943abe41baf53e2009c5e060f9aa5ea1e2d12
tree: 1dfa638498d0800f6fb9442287ce94c6e669bf9c
---

## Reasons

A fix of 7.487.00's and 7.489.00's delta passes, as their carry review asked (a must-fix before M3 runs): a rerun of a pass forgot what its first attempt recorded putting. Its regression tests (registered) are each red against train 32's code with the fix reverted.
