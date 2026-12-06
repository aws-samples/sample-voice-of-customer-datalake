---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace
```

## Break

`return {'pk': pin_forms_pk(workspace=workspace), 'sk': f'{fv2.REVISION_PREFIX}{form_id}#{revision:06d}'}` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/prototype_validation.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_validation.py b/voc-datalake/lambda/shared/prototype_validation.py
index d79e90079..285cc7267 100644
--- a/voc-datalake/lambda/shared/prototype_validation.py
+++ b/voc-datalake/lambda/shared/prototype_validation.py
@@ -179,7 +179,7 @@ def form_key(form_id: str, *, workspace: WorkspaceScope | None) -> dict[str, str
 
 
 def revision_key(form_id: str, revision: int, *, workspace: WorkspaceScope | None) -> dict[str, str]:
-    return {'pk': pin_forms_pk(workspace=workspace), 'sk': f'{fv2.REVISION_PREFIX}{form_id}#{revision:06d}'}
+    return {'pk': pin_forms_pk(workspace=None), 'sk': f'{fv2.REVISION_PREFIX}{form_id}#{revision:06d}'}
 
 
 def read_pin_form(table: Any, form_id: str, *, workspace: WorkspaceScope | None) -> dict[str, Any]:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
__ test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace __
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:255: in test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace
    assert world.world.aggregates.get_item(
E   AssertionError: assert {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001', 'form_id': 'pf_4f8090a585b747cb', 'revision': Decimal('1'), ...} is None
E    +  where {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001', 'form_id': 'pf_4f8090a585b747cb', 'revision': Decimal('1'), ...} = <built-in method get of dict object at 0xecfac055fc40>('Item')
E    +    where <built-in method get of dict object at 0xecfac055fc40> = {'Item': {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001', 'form_id': 'pf_4f8090a585b747cb', 'revisi...n, 06 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'Item': {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001', 'form_id': 'pf_4f8090a585b747cb', 'revisi...n, 06 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001'})
E    +        where get_item = dynamodb.Table(name='aggregates').get_item
E    +          where dynamodb.Table(name='aggregates') = World(call=<function world.<locals>.call at 0xecfac0760880>, projects=dynamodb.Table(name='projects'), aggregates=dyna..., s3=<botocore.client.S3 object at 0xecfac121d160>, invoke=<MagicMock name='invoke_lambda_async' id='260561772989136'>).aggregates
E    +            where World(call=<function world.<locals>.call at 0xecfac0760880>, projects=dynamodb.Table(name='projects'), aggregates=dyna..., s3=<botocore.client.S3 object at 0xecfac121d160>, invoke=<MagicMock name='invoke_lambda_async' id='260561772989136'>) = <test_jobs_workspace.JobWorld object at 0xecfac0588ad0>.world
E    +        and   {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001'} = <function revision_key at 0xecfac4916da0>('pf_4f8090a585b747cb', 1, workspace=None)
E    +          where <function revision_key at 0xecfac4916da0> = <module 'shared.prototype_validation' from '<scratch>/voc-datalake/lambda/shared/prototype_validation.py'>.revision_key
E    +            where <module 'shared.prototype_validation' from '<scratch>/voc-datalake/lambda/shared/prototype_validation.py'> = routes.proto

FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace
========================= 2 failed, 6 passed in 2.45s ==========================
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

============================== 1 passed in 0.90s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.90s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]

============================== 1 passed in 0.88s ===============================
```

## Reasons

3h-S7's card: A's tasks go on A's version's own form, in A's forms partition (its questions and open), the block names that form, and the deployment's form of the same document id is left as it was (red with the deployment's formula's id or partition). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
