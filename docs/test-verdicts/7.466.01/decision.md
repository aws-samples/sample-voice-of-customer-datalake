---
item: 7.466.01
change: kind feature -> fix
proposed_by: voc-mp-h
reviewer: 
sha: 
tree: 
---

## Reasons

A fix to 7.436.00's import-processed step: an archived object whose restore expired between the listing and the GET now stops the step as object_archived instead of a raw InvalidObjectState. No new behaviour; the test that pins it is red with the fix removed.
