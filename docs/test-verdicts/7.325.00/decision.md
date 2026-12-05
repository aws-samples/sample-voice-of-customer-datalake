---
item: 7.325.00
change: kind feature -> fix
proposed_by: voc-mp-e/author
reviewer: voc-eval3/1
sha: c92ac348ab54b355f2b520c35aca205fe040abac
tree: f9877e613d9b0839a347874122bdcdf655a64535
---

## Reasons

It closes 7.295.00's Open item: a workspace hard-deleted with live projects left its projects' voice session rows behind (D5). Nothing a person does changes; the hard delete now removes rows it should already have removed, so it is a fix, its regression tests red with the release dropped or widened.
