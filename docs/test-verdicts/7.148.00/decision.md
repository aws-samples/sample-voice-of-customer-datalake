---
item: 7.148.00
change: kind feature -> fix
proposed_by: voc-mp-d/author
reviewer: voc-eval/40
sha: c0f32e83c
tree: a9ad79bb031539cccc9fb5cf1a004f6766719d27
---

## Reasons

7.148.00 is a P1 privacy fix found by a live check: a project's delete left its review links, and a reviewer's reply still wrote into the deleted series. No new behaviour or route: delete_project removes the project's links and their registry rows, a link's create refuses once the delete has begun, and the reply route makes the document check the two other reviewer routes already make. Its proof is the regression suite test_project_delete_review_links.py, 13 of its 17 cases red on 7.136.00's code (the 4 green there pin what already held).
