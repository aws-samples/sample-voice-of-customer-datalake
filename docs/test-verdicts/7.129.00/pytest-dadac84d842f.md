---
item: 7.129.00
test: voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_every_threaded_comment_route_has_its_isolation_case
digest: 6e3fde5564a9c5fa72d23915be176e22bd3481d9697b121b3bf5755fc111df70
verdict: ACCEPT
evaluator: voc-eval/127
author: voc-mp-d/author
sha: 24f3a1e74
tree: 88ca6bd6fd8b90ed3bd4ccc25ff4fc5c67532477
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 24f3a1e74, the carry's base.
with the change copied in from voc-mp-i's working tree, where the author left it unstaged: its 16 files, among them
`test_comment_routes_workspace.py` (sha256 11c35dbe516955f1...), `document_review_routes.py` (d600a7597799...),
`projects_handler.py` (386d2caecd7f...) and `project_access.py` (52f05ded13a7...). The `tree` above is therefore the
base's (nothing was staged); the change is named by those files. Recorded at 6f8c7adfb as voc-lead asked. Python
3.15.2. The author's tree was not edited.

## Break

The comment routes are put back under `NOT_YET` (3h-S5), refused in a workspace again, with one code line after the dict (written after it as it is now: S8-4 changed the dict's last lines).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -445,6 +445,7 @@
               ('POST', f'{_P}/personas/generate'), ('POST', f'{_P}/research'),
               ('POST', f'{_P}/documents/merge')),
 }
+NOT_YET.update(dict.fromkeys(COMMENT_ROUTES, '3h-S5'))
 #: The reads that resolve fresh anyway: the member picker answers addresses, so a member removed a moment ago in
 #: another container must not list them.
 _FRESH_READS: Final = frozenset({('GET', f'{_P}/members/candidates')})
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py F          [100%]
voc-datalake/lambda/api/test/test_comment_routes_workspace.py:148: in test_every_threaded_comment_route_has_its_isolation_case
E   AssertionError: assert False
E    +  where False = <built-in method isdisjoint of frozenset object at 0xfb557b862dc0>({('GET', '/company-personas'): '3h-S3c', ('POST', '/company-personas/generate'): '3h-S3c', ('POST', '/company-personas/import'): '3h-S3c', ('GET', '/company-personas/jobs'): '3h-S3c', ...})
E    +    where <built-in method isdisjoint of frozenset object at 0xfb557b862dc0> = frozenset({('DELETE', '/projects/<project_id>/documents/<document_id>/comments/<comment_id>'), ('GET', '/projects/<pro...<comment_id>/replies'), ('POST', '/projects/<project_id>/documents/<document_id>/comments/<comment_id>/resolve'), ...}).isdisjoint
E    +      where frozenset({('DELETE', '/projects/<project_id>/documents/<document_id>/comments/<comment_id>'), ('GET', '/projects/<pro...<comment_id>/replies'), ('POST', '/projects/<project_id>/documents/<document_id>/comments/<comment_id>/resolve'), ...}) = projects_handler.COMMENT_ROUTES
E    +    and   {('GET', '/company-personas'): '3h-S3c', ('POST', '/company-personas/generate'): '3h-S3c', ('POST', '/company-personas/import'): '3h-S3c', ('GET', '/company-personas/jobs'): '3h-S3c', ...} = projects_handler.NOT_YET
FAILED voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_every_threaded_comment_route_has_its_isolation_case
========================= 1 failed, 1 warning in 0.61s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** It pins the release's routing decision: the threaded comment routes are exactly the routes this file has a case for, all of them threaded and none of them still refused (`NOT_YET`). Its expected set is the file's own literal table, not one the code computes. Broken, the routes are refused again: line 146. A structural guard; the behaviour itself is pinned by the other cases.
- **Real path.** The projects API runs end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own document and threads of the same ids; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 44 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
