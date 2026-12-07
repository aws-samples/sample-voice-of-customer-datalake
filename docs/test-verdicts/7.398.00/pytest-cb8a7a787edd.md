---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_view_sums_their_answers_over_their_forms_own_revisions
digest: 69d1a64a1df686edeccaf7c75f46e67992052e036b78ab3499e3577e741e779b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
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

The Validate step's testers' card is saved in its workspace (3h-S7's card, docs/multi-workspace.md's project plan), and with it the projects API has no route left in NOT_YET: every project route acts…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_view_sums_their_answers_over_their_forms_own_revisions
```

## Break

`rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(pin_forms_pk(workspace=workspace))` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/prototype_validation.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_validation.py b/voc-datalake/lambda/shared/prototype_validation.py
index d79e90079..9856266cb 100644
--- a/voc-datalake/lambda/shared/prototype_validation.py
+++ b/voc-datalake/lambda/shared/prototype_validation.py
@@ -357,7 +357,7 @@ def public_card(form: Mapping[str, Any]) -> dict[str, Any]:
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

The test file run on this break; its section, red at its own assertion:

```
____ test_a_members_view_sums_their_answers_over_their_forms_own_revisions _____
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:328: in test_a_members_view_sums_their_answers_over_their_forms_own_revisions
    assert summary.call_args.args[2] == expected
E   AssertionError: assert {1: {'languag..., ...}], ...}} == {1: {'languag..., ...}], ...}}
E     
E     Differing items:
E     {1: {'language': 'fr', 'languages': ['en'], 'welcome': {'enabled': True, 'title': {'en': 'Prototype feedback'}, 'descr...: [{'id': 'q_text', 'type': 'open_text', 'headline': {'en': 'What should change here?'}, 'required': True, ...}], ...}} != {1: {'language': 'en', 'languages': ['en'], 'welcome': {'enabled': True, 'title': {'en': 'Prototype feedback'}, 'descr...: [{'id': 'q_text', 'type': 'open_text', 'headline': {'en': 'What should change here?'}, 'required': True, ...}], ...}}
E     Left contains 1 more item:
E     {2: {'endings': [{'id': 'end_thanks',
E                  ...
E     
E     ...Full output truncated, use '-vv' to show

FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_view_sums_their_answers_over_their_forms_own_revisions
========================= 1 failed, 7 passed in 2.24s ==========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.83s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.83s ===============================
```

## Reasons

The view's results read A's form's earlier revisions in A's forms partition: A's snapshot of revision 1, never the deployment's partition's snapshots under the same form id (an other-language twin of revision 1 and a revision 2 only it holds; red with ``revisions_of`` read, or called, in the deployment's partition). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
