---
item: 7.132.00
test: voc-datalake/lambda/api/test/test_review_links_workspace.py::test_every_threaded_link_route_has_its_isolation_case
digest: 0f731c3b6d8bc32daa13a5ce55309563c0976c6a7f0783a81479aa7a06919b4b
verdict: ACCEPT
evaluator: voc-eval/26
author: voc-mp-d/author
sha: 6f8c7adfb
tree: aa58ee1ba56c35196f766033e2ce2af146c68cda
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A document's review link and its reviewers take the request's workspace (3h-S5 part 2): with the seam on, a member makes, reads and revokes the link of their workspace's document there only (the deployment keeps a routing row naming the workspace); a reviewer opening a workspace's link reads and comments on that workspace's document only, and only while the workspace is active; a link of a workspace being deleted is gone before its row is read; the board's sign-up trigger admits a workspace link's audience only while the workspace is active, reading the link from that workspace. With the seam off, as in every deployment until the flip, every link is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_review_links_workspace.py::test_every_threaded_link_route_has_its_isolation_case
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to
voc-mp-i's working tree (the change unstaged on c9f771fc1; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

The link routes are put back under `NOT_YET` (3h-S5), refused in a workspace again, with one code line after the dict (a changed line starting with `*` would be read by the gate as a comment).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -401,6 +401,7 @@
               ('POST', f'{_P}/documents/suggest-brief'), ('POST', f'{_P}/product-report'),
               ('POST', f'{_DOC}/persona-review'), ('POST', f'{_DOC}/revise-from-comments')),
 }
+NOT_YET.update(dict.fromkeys(LINK_ROUTES, '3h-S5'))
 #: The reads that resolve fresh anyway: the member picker answers addresses, so a member removed a moment ago in
 #: another container must not list them.
 _FRESH_READS: Final = frozenset({('GET', f'{_P}/members/candidates')})
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_review_links_workspace.py F
voc-datalake/lambda/api/test/test_review_links_workspace.py:90: in test_every_threaded_link_route_has_its_isolation_case
E   AssertionError: assert False
FAILED voc-datalake/lambda/api/test/test_review_links_workspace.py::test_every_threaded_link_route_has_its_isolation_case
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical to voc-mp-i's working-tree file:

```
collected 1 item
voc-datalake/lambda/api/test/test_review_links_workspace.py .
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_review_links_workspace.py .
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_review_links_workspace.py .
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** It pins the release's routing decision: the threaded link routes are exactly the routes this file has a case for, all threaded, none still refused. Its expected set is the file's own literal table. Broken: line 90. A structural guard; the behaviour is pinned by the other cases.
- **Real path.** The routes run end to end over a moto table (the store edge), the seam's `RESOLVE` turned on by the
  fixture; the trigger runs its handler over moto tables; the key test compares the product's own functions.
- **Not a tautology.** Statuses, keys and rows are literals or read back from the tables.
- **Stable.** Green 3/3 after the restore (and the seven suites of this change, 200 passed, before the breaks); no
  clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
