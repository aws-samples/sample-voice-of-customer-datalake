---
item: 7.132.00
test: voc-datalake/lambda/api/test/test_review_links_workspace.py::test_every_threaded_link_route_has_its_isolation_case
digest: a186d72b604bb432c2ff8c1130ca381ff52291155c8cf633167f61253d9a0679
verdict: ACCEPT
evaluator: voc-eval/221
author: voc-mp-d/author
sha: 2c21dbb4c
tree: 70fee7cb4fa23d12dc33750fe590d17aa5af61b4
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.
voc-mp-i's working tree (the change unstaged on c9f771fc1; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

The link routes are put back under NOT_YET (3h-S5), refused in a workspace again, with one code line after the dict.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -455,6 +455,7 @@
     # part 3, the PRD / PR-FAQ, the product report and a decision's Pursue in its part 4, a job's delete, the live
     # count, the persona import, a documents merge, persona generation and research in its part 5.)
 }
+NOT_YET.update(dict.fromkeys(LINK_ROUTES, '3h-S8' if 'LINK_ROUTES' == 'PERSONA_RESEARCH_ROUTES' else '3h-S5'))
 #: The reads that resolve fresh anyway: the member picker answers addresses, so a member removed a moment ago in
 #: another container must not list them.
 _FRESH_READS: Final = frozenset({('GET', f'{_P}/members/candidates')})
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_review_links_workspace.py F            [100%]
voc-datalake/lambda/api/test/test_review_links_workspace.py:90: in test_every_threaded_link_route_has_its_isolation_case
E   AssertionError: assert False
E    +  where False = <built-in method isdisjoint of frozenset object at 0xf27527a1c2e0>({('GET', '/company-personas'): '3h-S3c', ('POST', '/company-personas/generate'): '3h-S3c', ('POST', '/company-personas/import'): '3h-S3c', ('GET', '/company-personas/jobs'): '3h-S3c', ...})
E    +    where <built-in method isdisjoint of frozenset object at 0xf27527a1c2e0> = frozenset({('DELETE', '/projects/<project_id>/documents/<document_id>/share'), ('GET', '/projects/<project_id>/documents/<document_id>/share'), ('POST', '/projects/<project_id>/documents/<document_id>/share')}).isdisjoint
E    +      where frozenset({('DELETE', '/projects/<project_id>/documents/<document_id>/share'), ('GET', '/projects/<project_id>/documents/<document_id>/share'), ('POST', '/projects/<project_id>/documents/<document_id>/share')}) = projects_handler.LINK_ROUTES
E    +    and   {('GET', '/company-personas'): '3h-S3c', ('POST', '/company-personas/generate'): '3h-S3c', ('POST', '/company-personas/import'): '3h-S3c', ('GET', '/company-personas/jobs'): '3h-S3c', ...} = projects_handler.NOT_YET
FAILED voc-datalake/lambda/api/test/test_review_links_workspace.py::test_every_threaded_link_route_has_its_isolation_case
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_review_links_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_review_links_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_review_links_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** It pins the release's routing decision: the threaded link routes are exactly the routes this file has a case for, all threaded, none still refused. Its expected set is the file's own literal table. Broken: line 90. A structural guard; the behaviour is pinned by the other cases.
- **Real path.** The routes run end to end over a moto table (the store edge), the seam's `RESOLVE` turned on by the
  fixture; the trigger runs its handler over moto tables; the key test compares the product's own functions.
- **Not a tautology.** Statuses, keys and rows are literals or read back from the tables.
- **Stable.** Green 3/3 after the restore (and the seven suites of this change, 200 passed, before the breaks); no
  clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
