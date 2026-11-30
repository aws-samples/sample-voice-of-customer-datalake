---
item: 7.200.00
change: exemption e2e no-user-flow 2fcef7746dca
proposed_by: voc-mp-d/author
reviewer: voc-eval/103
sha: cccce378b
tree: bfe275fe48133fd9afabe0da794451e8b265cdc5
---

## Reasons

Agreed. On the carry onto 7.199.00 the change is the first commit's line for line, only the release numbers
renumbered. Nothing under voc-datalake/frontend changes, and the project's delete route (api/projects_handler.py) is
unchanged: the same `DELETE /projects/<id>`, from the same page, with the same answer. What changes is what the delete
leaves stored:
- api/projects.py's delete now calls shared/comment_series_delete.py after the review links;
- shared/document_comments.py's `put_thread` checks the project's delete fence in one transaction with a deployment
  thread's put.

Once a project is deleted its threads were already unreachable (7.148.00: the reviewer routes answer the link-gone 404,
the project's routes its 404; those records hold), so their removal shows on no page. The sweep,
scripts/projects/sweep_deleted_project_reviews.py, is an operator's one-off command with no screen. So no user flow
changes for an end-to-end test to drive.

The behaviour is proven at the unit layer, through the real delete, the real `put_thread` and the real sweep script on
moto. All 23 of the item's registered cases are now accepted (voc-eval/103), each re-run here on a product break, red
at its own assertion, then green 3/3. That includes the 12 the first review could only judge as drafts: their breaks
sit in shared/comment_series_delete.py, a file this release adds, and in the sweep script, which the gate now takes as
product code.

The exemption is for the e2e layer only, and its reason describes the change accurately.

(The first review of this exemption, at d2d85fd36 as voc-eval/69, is the one this record replaces for the carry.)
