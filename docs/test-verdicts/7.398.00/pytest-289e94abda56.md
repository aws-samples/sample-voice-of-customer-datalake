---
item: 7.398.00
test: voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace
```

## Break

`return {'pk': pin_forms_pk(workspace=workspace), 'sk': f'{fv2.REVISION_PREFIX}{form_id}#{revision:06d}'}` made `workspace=None` (the deployment's) in `voc-datalake/lambda/shared/prototype_validation.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_validation.py b/voc-datalake/lambda/shared/prototype_validation.py
--- a/voc-datalake/lambda/shared/prototype_validation.py
+++ b/voc-datalake/lambda/shared/prototype_validation.py
@@ -179,7 +179,7 @@
 
 
 def revision_key(form_id: str, revision: int, *, workspace: WorkspaceScope | None) -> dict[str, str]:
-    return {'pk': pin_forms_pk(workspace=workspace), 'sk': f'{fv2.REVISION_PREFIX}{form_id}#{revision:06d}'}
+    return {'pk': pin_forms_pk(workspace=None), 'sk': f'{fv2.REVISION_PREFIX}{form_id}#{revision:06d}'}
 
 
 def read_pin_form(table: Any, form_id: str, *, workspace: WorkspaceScope | None) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py F       [100%]
voc-datalake/lambda/api/test/test_validation_routes_workspace.py:255: in test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace
E   AssertionError: assert {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001', 'form_id': 'pf_4f8090a585b747cb', 'revision': Decimal('1'), ...} is None
E    +  where {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001', 'form_id': 'pf_4f8090a585b747cb', 'revision': Decimal('1'), ...} = <built-in method get of dict object at 0xe52b8c25f380>('Item')
E    +    where <built-in method get of dict object at 0xe52b8c25f380> = {'Item': {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001', 'form_id': 'pf_4f8090a585b747cb', 'revisi...t, 19 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'Item': {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001', 'form_id': 'pf_4f8090a585b747cb', 'revisi...t, 19 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001'})
E    +        where get_item = dynamodb.Table(name='aggregates').get_item
E    +          where dynamodb.Table(name='aggregates') = World(call=<function world.<locals>.call at 0xe52b8c46c1a0>, projects=dynamodb.Table(name='projects'), aggregates=dyna..., s3=<botocore.client.S3 object at 0xe52b8d287770>, invoke=<MagicMock name='invoke_lambda_async' id='251975256961920'>).aggregates
E    +            where World(call=<function world.<locals>.call at 0xe52b8c46c1a0>, projects=dynamodb.Table(name='projects'), aggregates=dyna..., s3=<botocore.client.S3 object at 0xe52b8d287770>, invoke=<MagicMock name='invoke_lambda_async' id='251975256961920'>) = <test_jobs_workspace.JobWorld object at 0xe52b8c7030e0>.world
E    +        and   {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#pf_4f8090a585b747cb#000001'} = <function revision_key at 0xe52b9066dfe0>('pf_4f8090a585b747cb', 1, workspace=None)
E    +          where <function revision_key at 0xe52b9066dfe0> = <module 'shared.prototype_validation' from 'voc-datalake/lambda/shared/prototype_validation.py'>.revision_key
E    +            where <module 'shared.prototype_validation' from 'voc-datalake/lambda/shared/prototype_validation.py'> = routes.proto
FAILED voc-datalake/lambda/api/test/test_validation_routes_workspace.py::test_a_members_card_is_saved_on_their_versions_own_form_in_their_workspace
========================= 1 failed, 1 warning in 0.94s =========================
```

## Green

After `prototype_validation.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_validation_routes_workspace.py .       [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

## Reasons

3h-S7's card: A's tasks go on A's version's own form, in A's forms partition (its questions and open), the block names that form, and the deployment's form of the same document id is left as it was (red with the deployment's formula's id or partition). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
