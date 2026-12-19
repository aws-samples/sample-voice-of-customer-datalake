---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_view_sums_their_answers_over_their_forms_own_revisions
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_view_sums_their_answers_over_their_forms_own_revisions
```

## Break

`rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(pin_forms_pk(workspace=workspace))` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/prototype_validation.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_validation.py b/voc-datalake/lambda/shared/prototype_validation.py
--- a/voc-datalake/lambda/shared/prototype_validation.py
+++ b/voc-datalake/lambda/shared/prototype_validation.py
@@ -357,7 +357,7 @@
 def revisions_of(table: Any, form_id: str, *, workspace: WorkspaceScope | None) -> dict[int, dict[str, Any]]:
     """The form's earlier revisions' definitions by number (its ``FORMREV#`` snapshots, in ``workspace``'s forms
     partition)."""
-    rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(pin_forms_pk(workspace=workspace))
+    rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(pin_forms_pk(workspace=None))
                               & Key('sk').begins_with(f'{fv2.REVISION_PREFIX}{form_id}#')})
     out: dict[int, dict[str, Any]] = {}
     for row in rows:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py F       [100%]
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:328: in test_a_members_view_sums_their_answers_over_their_forms_own_revisions
E   AssertionError: assert {1: {'languag..., ...}], ...}} == {1: {'languag..., ...}], ...}}
E     
E     Differing items:
E     {1: {'language': 'fr', 'languages': ['en'], 'welcome': {'enabled': True, 'title': {'en': 'Prototype feedback'}, 'descr...: [{'id': 'q_text', 'type': 'open_text', 'headline': {'en': 'What should change here?'}, 'required': True, ...}], ...}} != {1: {'language': 'en', 'languages': ['en'], 'welcome': {'enabled': True, 'title': {'en': 'Prototype feedback'}, 'descr...: [{'id': 'q_text', 'type': '
E     Left contains 1 more item:
E     {2: {'endings': [{'id': 'end_thanks',
E                  ...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_view_sums_their_answers_over_their_forms_own_revisions
========================= 1 failed, 1 warning in 0.93s =========================
```

## Green

After `prototype_validation.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

## Reasons

The view's results read A's form's earlier revisions in A's forms partition: A's snapshot of revision 1, never the deployment's partition's snapshots under the same form id (an other-language twin of revision 1 and a revision 2 only it holds; red with ``revisions_of`` read, or called, in the deployment's partition). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
