---
item: 7.129.00
test: voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_every_threaded_comment_route_has_its_isolation_case
digest: 5fbad41c8564f49c109caba97701646dd5c7386ffa03db51f63b74c4e5ba895b
verdict: ACCEPT
evaluator: voc-eval/27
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

A document's comment threads take the request's workspace through 7.103.00's seam (3h-S5 part 1): with the seam on, a member lists, opens, replies on, reopens and deletes the threads of their workspace's document only, never the deployment's or another workspace's of the same ids; a thread delete's record names the workspace; a workspace viewer reads the threads but changes nobody else's; the review link's routes stay refused in a workspace until part 2. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_every_threaded_comment_route_has_its_isolation_case
```

Every run below is this command, run from the root of a scratch tree at 6f8c7adfb (voc-mp-i's base, on origin)
with the change copied in from voc-mp-i's working tree, where the author left it unstaged: its 16 files, among them
`test_comment_routes_workspace.py` (sha256 11c35dbe516955f1...), `document_review_routes.py` (d600a7597799...),
`projects_handler.py` (386d2caecd7f...) and `project_access.py` (52f05ded13a7...). The `tree` above is therefore the
base's (nothing was staged); the change is named by those files. Recorded at 6f8c7adfb as voc-lead asked. Python
3.15.2. The author's tree was not edited.

## Break

The comment routes are put back under `NOT_YET` (3h-S5), refused in a workspace again, with one code line after the dict (a changed line starting with `*` would be read by the gate as a comment).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -393,6 +393,7 @@
               ('POST', f'{_P}/documents/suggest-brief'), ('POST', f'{_P}/product-report'),
               ('POST', f'{_DOC}/persona-review'), ('POST', f'{_DOC}/revise-from-comments')),
 }
+NOT_YET.update(dict.fromkeys(COMMENT_ROUTES, '3h-S5'))
 #: The reads that resolve fresh anyway: the member picker answers addresses, so a member removed a moment ago in
 #: another container must not list them.
 _FRESH_READS: Final = frozenset({('GET', f'{_P}/members/candidates')})
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py F
voc-datalake/lambda/api/test/test_comment_routes_workspace.py:146: in test_every_threaded_comment_route_has_its_isolation_case
E   AssertionError: assert False
FAILED voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_every_threaded_comment_route_has_its_isolation_case
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical to voc-mp-i's working-tree file:

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py .
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py .
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py .
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** It pins the release's routing decision: the threaded comment routes are exactly the routes this file has a case for, all of them threaded and none of them still refused (`NOT_YET`). Its expected set is the file's own literal table, not one the code computes. Broken, the routes are refused again: line 146. A structural guard; the behaviour itself is pinned by the other cases.
- **Real path.** The projects API runs end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own document and threads of the same ids; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 44 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/27, tree aa58ee1b: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/api/projects_handler.py) red at line 148, green 3/3 (0.55, 0.53, 0.52 s).
