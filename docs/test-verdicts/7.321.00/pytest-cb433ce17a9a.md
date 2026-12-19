---
item: 7.321.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_saves_the_workspaces_own_tokens_only
digest: 33092a239e596edcd0f5448d353281a310b383384acaa64a0ced1e9a1e7b956a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context per workspace, part 2b, its second slice: a workspace's own Figma and GitHub tokens, and its Figma references (no behaviour change with the projects' switch off).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_saves_the_workspaces_own_tokens_only
```

## Break

In `voc-datalake/lambda/api/settings_handler.py`, `{'actor': actor_from_event(app.current_event.raw_event), 'fields': changed})` became `{'actor': actor_from_event(app.current_event.raw_event), 'fields': sorted(INTEGRATION_FIELDS)})  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1609,7 +1609,7 @@
             # a retry repeats, row and write (a row may name a change that a failed write did not make).
             checked_credentials(DESIGN_TOOLS_CREDENTIALS, tokens)
             _record_in_workspace(workspace, TOKENS_CHANGE_KIND,
-                                 {'actor': actor_from_event(app.current_event.raw_event), 'fields': changed})
+                                 {'actor': actor_from_event(app.current_event.raw_event), 'fields': sorted(INTEGRATION_FIELDS)})  # voc-eval3 break
         save_design_tools(ssm, prefix, workspace.ws, stored=stored, values=tokens, key_id=key_id)
     except (ClientError, BotoCoreError, MalformedCredentials) as e:
         logger.exception("A workspace's design-tool tokens could not be saved")
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_design_objects_workspace.py F          [100%]
voc-datalake/lambda/api/test/test_design_objects_workspace.py:571: in test_a_workspace_admin_saves_the_workspaces_own_tokens_only
E   AssertionError: assert (['figma_toke...'], 'sub-ada') == (['figma_token'], 'sub-ada')
E     
E     At index 0 diff: ['figma_token', 'github_token'] != ['figma_token']
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspace_admin_saves_the_workspaces_own_tokens_only
========================= 1 failed, 1 warning in 1.40s =========================
```

## Green

After `settings_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]
========================= 1 passed, 1 warning in 1.40s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]
========================= 1 passed, 1 warning in 1.36s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]
========================= 1 passed, 1 warning in 1.49s =========================
```

## Reasons

`test_a_workspace_admin_saves_the_workspaces_own_tokens_only`: as its name says. Real path: the settings API's design routes (api/settings_handler.py) through the handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.321.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
