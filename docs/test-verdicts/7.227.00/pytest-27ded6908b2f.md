---
item: 7.227.00
test: voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_the_avatar_is_asked_for_in_the_workspace_with_its_project
digest: b88b52a853f87226624068e954c0502fb7c8a12bf1cef058ae51cd27c746bb01
verdict: ACCEPT
evaluator: voc-eval/135
author: voc-mp-e/author
sha: 29b53bc5b
tree: fe1b71ecf7928d4223583c067d212d924cfc32a8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The job delete, the feedback preview, the persona import and the documents merge run in the request's workspace (3h S8-5a): the delete removes the workspace's job row only, through its view; the preview's count is the workspace's, cached per scope, and its estimate scans nothing in a workspace (too thin: the wizard waits for the exact count); the importer's and merger's jobs run in their workspace; a workspace's persona asks for no avatar image and writes nothing until 3h-S6; the deployment is unchanged with the seam off.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_the_avatar_is_asked_for_in_the_workspace_with_its_project
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 29b53bc5b, the carry's base.

## Break

The importer asks for the avatar as the deployment's (no workspace).

```diff
diff --git a/voc-datalake/lambda/jobs/persona_importer/handler.py b/voc-datalake/lambda/jobs/persona_importer/handler.py
--- a/voc-datalake/lambda/jobs/persona_importer/handler.py
+++ b/voc-datalake/lambda/jobs/persona_importer/handler.py
@@ -200,7 +200,7 @@
     # object so a project delete removes only avatars it owns (flat key space). In a workspace none is made until
     # 3h-S6 serves workspace avatars (api/projects.py `generate_persona_avatar` answers no avatar): the persona shows
     # the no-avatar fallback.
-    avatar_result = generate_persona_avatar(dict(item), RAW_DATA_BUCKET, project_id=project_id, workspace=workspace)
+    avatar_result = generate_persona_avatar(dict(item), RAW_DATA_BUCKET, project_id=project_id, workspace=None)
     if avatar_result.get('avatar_url'):
         item['avatar_url'] = avatar_result['avatar_url']
         item['avatar_prompt'] = avatar_result.get('avatar_prompt', '')
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py F [100%]
voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py:100: in test_the_avatar_is_asked_for_in_the_workspace_with_its_project
E   AssertionError: assert ('p1', None, ...8#PROJECT#p1') == ('p1', Worksp...8#PROJECT#p1')
E     
E     At index 1 diff: None != WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py::test_the_avatar_is_asked_for_in_the_workspace_with_its_project
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/persona_importer/test/test_persona_import_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The avatar is asked for in the workspace with its project.
- **Real path.** The real Projects API handler and the real persona importer, merger, document generator and preview over the suite's moto world and request scopes; only the model and the image call are recorded stubs.
- **Not a tautology.** The expected rows, counts, answers and calls are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the importer asks for the avatar as the deployment's (no workspace)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b), the first record of this test: the Break, Red and Green above are this run's.
