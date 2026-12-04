---
item: 7.298.00
test: voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_every_threaded_prototype_route_has_its_isolation_case
digest: f7825cd61ded35acf8df70d4df3ca9027411421d117714e63f23adfa4375b24a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

A prototype's outline and walkthrough take their workspace, and the prototype store keeps its own (3h-S7, part 2a): in a workspace a version's row, its object under `ws/{ws}/` and its pin form (under the workspace's own form id, stored on the row) are the workspace's; a save is the next version there; a saved version's pins and feedback are read from its own form; with the switch off a save is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_every_threaded_prototype_route_has_its_isolation_case
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd26f0997, the carry's HEAD (it descends from each item's parent).

## Break

The prototype routes are left out of `THREADED_ROUTES` (their family no longer joins the union).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -470,7 +470,7 @@
     ('POST', f'{_P}/documents'), ('PUT', _DOC), ('GET', f'{_DOC}/versions'),
     ('POST', f'{_DOC}/versions/<version_id>/restore'), ('POST', f'{_DOC}/duplicate'),
     ('PUT', _PERSONA), ('PUT', f'{_PERSONA}/protection'), ('POST', f'{_PERSONA}/notes'),
-}).union(*THREADED_FAMILIES.values())
+}).union(*(family for family in THREADED_FAMILIES.values() if family is not PROTOTYPE_ROUTES))
 
 
 def _family(slice_id: str, *routes: tuple[str, str]) -> dict[tuple[str, str], str]:
```

## Red

```
__________ test_every_threaded_prototype_route_has_its_isolation_case __________
<scratch>/voc-datalake/lambda/api/test/test_prototype_routes_workspace.py:133: in test_every_threaded_prototype_route_has_its_isolation_case
    assert projects_handler.PROTOTYPE_ROUTES <= projects_handler.THREADED_ROUTES
E   AssertionError: assert frozenset({('...alkthrough')}) <= frozenset({('..._sub>'), ...})
E     
E     Extra items in the left set:
E     ('GET', '/projects/<project_id>/prototypes/<document_id>/outline')
E     ('GET', '/projects/<project_id>/prototypes/<document_id>/walkthrough')
E     ('PUT', '/projects/<project_id>/prototypes/<document_id>/walkthrough')
FAILED <scratch>/voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_every_threaded_prototype_route_has_its_isolation_case
============================== 1 failed in 0.61s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_every_threaded_prototype_route_has_its_isolation_case
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **Tests the item.** Every threaded prototype route has its isolation case.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) with the real pin, prototype and document stores over the suite's moto tables and bucket; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows, keys and texts are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (the prototype routes are left out of `THREADED_ROUTES` (their family no longer joins the union)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.298.00 (tree 7074298d, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.298.00 (tree 65319a22, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
