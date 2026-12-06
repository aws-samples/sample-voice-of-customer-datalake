---
item: 7.132.00
test: voc-datalake/lambda/api/test/test_review_links_workspace.py::test_every_threaded_link_route_has_its_isolation_case
digest: a08b6797dfe6584933f30bda8fc89531ca7fe496f8484be6b30c43fedcbed401
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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

The link routes are put back under NOT_YET (3h-S5), refused in a workspace again, with one code line after the dict. (Restated by voc-eval2/1 at b2c95a0af: the comment after NOT_YET's brace grew in a later release, so the context lines are today's; the added line is the same.).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -500,6 +500,7 @@
     # part 3, the PRD / PR-FAQ, the product report and a decision's Pursue in its part 4, a job's delete, the live
     # count, the persona import, a documents merge, persona generation and research in its part 5.)
 }
+NOT_YET.update(dict.fromkeys(LINK_ROUTES, '3h-S8' if 'LINK_ROUTES' == 'PERSONA_RESEARCH_ROUTES' else '3h-S5'))
 #: The reads that resolve fresh anyway: the member picker answers addresses, so a member removed a moment ago in
 #: another container must not list them; and the voice offers and a session's state, GETs that write
 #: (shared/voice_sessions.py ``offer`` saves the caller's sessions left without End, ``status`` ends a URL never used
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_every_threaded_link_route_has_its_isolation_case _____________
voc-datalake/lambda/api/test/test_review_links_workspace.py:90: in test_every_threaded_link_route_has_its_isolation_case
    assert projects_handler.LINK_ROUTES.isdisjoint(projects_handler.NOT_YET)
E   AssertionError: assert False
E    +  where False = <built-in method isdisjoint of frozenset object at 0xe322725d4900>({('GET', '/projects/<project_id>/documents/<document_id>/share'): '3h-S5', ('DELETE', '/projects/<project_id>/documents/<document_id>/share'): '3h-S5', ('POST', '/projects/<project_id>/documents/<document_id>/share'): '3h-S5'})
E    +    where <built-in method isdisjoint of frozenset object at 0xe322725d4900> = frozenset({('DELETE', '/projects/<project_id>/documents/<document_id>/share'), ('GET', '/projects/<project_id>/documents/<document_id>/share'), ('POST', '/projects/<project_id>/documents/<document_id>/share')}).isdisjoint
E    +      where frozenset({('DELETE', '/projects/<project_id>/documents/<document_id>/share'), ('GET', '/projects/<project_id>/documents/<document_id>/share'), ('POST', '/projects/<project_id>/documents/<document_id>/share')}) = projects_handler.LINK_ROUTES
E    +    and   {('GET', '/projects/<project_id>/documents/<document_id>/share'): '3h-S5', ('DELETE', '/projects/<project_id>/documents/<document_id>/share'): '3h-S5', ('POST', '/projects/<project_id>/documents/<document_id>/share'): '3h-S5'} = projects_handler.NOT_YET
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_review_links_workspace.py::test_every_threaded_link_route_has_its_isolation_case
============================== 1 failed in 0.54s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_review_links_workspace.py .            [100%]

============================== 1 passed in 0.50s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_review_links_workspace.py .            [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_review_links_workspace.py .            [100%]

============================== 1 passed in 0.48s ===============================
```

## Reasons

- **Tests the item.** It pins the release's routing decision: the threaded link routes are exactly the routes this file has a case for, all threaded, none still refused. Its expected set is the file's own literal table. Broken: line 90. A structural guard; the behaviour is pinned by the other cases.
- **Real path.** The routes run end to end over a moto table (the store edge), the seam's `RESOLVE` turned on by the
  fixture; the trigger runs its handler over moto tables; the key test compares the product's own functions.
- **Not a tautology.** Statuses, keys and rows are literals or read back from the tables.
- **Stable.** Green 3/3 after the restore (and the seven suites of this change, 200 passed, before the breaks); no
  clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
