---
item: 7.197.00
change: kind feature -> fix
proposed_by: voc-mp-d/author
reviewer: voc-eval/100
sha: 0974c6d95
tree: e7556987e5796f36dab32cd004871ff7c39cfc00
---

## Reasons

7.150.00 is a P3 fix found by a live check: a deleted or never-made project's sub-routes answered a deployment admin 200 with empty results, where every other caller got the project's 404. No new behaviour or route: the projects API's middleware reads the project's META for a deployment admin too (the gate's own read) and answers that 404; the project's own DELETE still reaches a delete that began and stopped. Its proof is test_admin_deleted_project_404.py, 19 of its 24 cases red on 7.148.00's handler (the 5 green there pin what already held).

Reviewed again on the carry onto 7.196.00 (0974c6d95): the carried lambda change is 55b731800's line for line (172 changed lines), only the release number renumbered in comments and docstrings. In projects_handler.py the middleware calls `_require_live_for_admin` for a deployment admin outside a workspace's membership; that is one projected read of the project's META per such request, and it adds no route, field or write. Its 6 registered cases were re-run here on their behaviour breaks, each red at its own assertion, then green 3/3. So the first review holds.
