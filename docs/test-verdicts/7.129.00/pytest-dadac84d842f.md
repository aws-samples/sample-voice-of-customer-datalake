---
item: 7.129.00
test: voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_every_threaded_comment_route_has_its_isolation_case
digest: 9637d321fa866c1395bc21616401497b4a271ee9360600d5d37ac88c1f9a53d3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.
with the change copied in from voc-mp-i's working tree, where the author left it unstaged: its 16 files, among them
`test_comment_routes_workspace.py` (sha256 11c35dbe516955f1...), `document_review_routes.py` (d600a7597799...),
`projects_handler.py` (386d2caecd7f...) and `project_access.py` (52f05ded13a7...). The `tree` above is therefore the
base's (nothing was staged); the change is named by those files. Recorded at 6f8c7adfb as voc-lead asked. Python
3.15.2. The author's tree was not edited.

## Break

The comment routes are put back under NOT_YET (3h-S5), refused in a workspace again, with one code line after the dict. (Restated by voc-eval2/1 at b2c95a0af: the comment after NOT_YET's brace grew in a later release, so the context lines are today's; the added line is the same.)

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -499,3 +499,4 @@
     # count, the persona import, a documents merge, persona generation and research in its part 5.)
 }
+NOT_YET.update(dict.fromkeys(COMMENT_ROUTES, '3h-S8' if 'COMMENT_ROUTES' == 'PERSONA_RESEARCH_ROUTES' else '3h-S5'))
 #: The reads that resolve fresh anyway: the member picker answers addresses, so a member removed a moment ago in
```

## Red

```
___________ test_every_threaded_comment_route_has_its_isolation_case ___________
<scratch>/voc-datalake/lambda/api/test/test_comment_routes_workspace.py:148: in test_every_threaded_comment_route_has_its_isolation_case
    assert projects_handler.COMMENT_ROUTES.isdisjoint(projects_handler.NOT_YET)
E   AssertionError: assert False
E    +  where False = <built-in method isdisjoint of frozenset object at 0xf92f5209ea40>({('PUT', '/projects/<project_id>/validation/form'): '3h-S7', ('DELETE', '/projects/<project_id>'): '3h-S4', ('POST', '...ment_id>/drafts'): '3h-S7', ('GET', '/projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>'): '3h-S7', ...})
E    +    where <built-in method isdisjoint of frozenset object at 0xf92f5209ea40> = frozenset({('DELETE', '/projects/<project_id>/documents/<document_id>/comments/<comment_id>'), ('GET', '/projects/<pro...<comment_id>/replies'), ('POST', '/projects/<project_id>/documents/<document_id>/comments/<comment_id>/resolve'), ...}).isdisjoint
E    +      where frozenset({('DELETE', '/projects/<project_id>/documents/<document_id>/comments/<comment_id>'), ('GET', '/projects/<pro...<comment_id>/replies'), ('POST', '/projects/<project_id>/documents/<document_id>/comments/<comment_id>/resolve'), ...}) = projects_handler.COMMENT_ROUTES
E    +    and   {('PUT', '/projects/<project_id>/validation/form'): '3h-S7', ('DELETE', '/projects/<project_id>'): '3h-S4', ('POST', '...ment_id>/drafts'): '3h-S7', ('GET', '/projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>'): '3h-S7', ...} = projects_handler.NOT_YET
FAILED <scratch>/voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_every_threaded_comment_route_has_its_isolation_case
============================== 1 failed in 0.57s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_every_threaded_comment_route_has_its_isolation_case
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

## Reasons

- **Tests the item.** It pins the release's routing decision: the threaded comment routes are exactly the routes this file has a case for, all of them threaded and none of them still refused (`NOT_YET`). Its expected set is the file's own literal table, not one the code computes. Broken, the routes are refused again: line 146. A structural guard; the behaviour itself is pinned by the other cases.
- **Real path.** The projects API runs end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own document and threads of the same ids; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 44 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
