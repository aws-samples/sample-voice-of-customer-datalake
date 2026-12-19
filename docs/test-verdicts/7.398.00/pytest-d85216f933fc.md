---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object[A]
digest: 959b664ddb13016734d9ab7490586ca1e47f754d8db576568fbf1fbfba38ad58
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Validate step's testers' card is saved in its workspace (3h-S7's card, docs/multi-workspace.md's project plan), and with it the projects API has no route left in NOT_YET: every project route acts…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object[A]'
```

## Break

`shows_card = _shows_card(project_id, version, workspace=workspace)` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/project_validation_routes.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/project_validation_routes.py b/voc-datalake/lambda/shared/project_validation_routes.py
--- a/voc-datalake/lambda/shared/project_validation_routes.py
+++ b/voc-datalake/lambda/shared/project_validation_routes.py
@@ -492,7 +492,7 @@
     if workspace is not None and not is_pin_form_id(version.get(PIN_FORM_FIELD)):
         raise NotFoundError('This prototype has no feedback form: build a new version of it first')
     form_id = form_id_of(version)
-    shows_card = _shows_card(project_id, version, workspace=workspace)
+    shows_card = _shows_card(project_id, version, workspace=None)
     forms = _forms()
     card: dict[str, Any] = {}
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py F       [100%]
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:342: in test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object
E   AssertionError: assert False is ('A' == 'A'
E    +  where False = <built-in method get of dict object at 0xe6a78bb6bec0>('card_in_prototype')
E    +    where <built-in method get of dict object at 0xe6a78bb6bec0> = {'criteria': [{'id': 'c000001', 'text': 'alderbrook criterion', 'target': 4}], 'tasks': [{'id': 't000001', 'text': 'Find the invoice'}], 'revision': 2, 'prototype_document_id': 'proto_1', ...}.get
E    +      where {'criteria': [{'id': 'c000001', 'text': 'alderbrook criterion', 'target': 4}], 'tasks': [{'id': 't000001', 'text': 'Find the invoice'}], 'revision': 2, 'prototype_document_id': 'proto_1', ...} = _block(<test_jobs_workspace.JobWorld object at 0xe6a78bfbb0e0>, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'proj_20261128090000_aaaa0000')
E     
E       A)
FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_shown_in_the_prototype_by_their_versions_own_object[A]
========================= 1 failed, 1 warning in 0.89s =========================
```

## Green

After `project_validation_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

## Reasons

Whether the card is drawn in the prototype (``card_in_prototype``) is read off A's version's own object under A's prefix, never the deployment's object under the same ids: only the marked one holds the card widget's marker (red with ``_shows_card`` reading the deployment's object). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
