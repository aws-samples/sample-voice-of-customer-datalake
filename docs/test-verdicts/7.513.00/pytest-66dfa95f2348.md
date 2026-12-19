---
item: 7.513.00
test: voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_a_company_board_in_a_workspace_reads_the_workspaces_own_domains
digest: 70b617a5a5445d42eb01ebffacd8223864ac0cf9d8326edd23dfb5c55f7c4c1a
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

3h, the feedback boards' workspace form, B3b (voc-mp-g's B3 design, ~/reports/voc-mp-g-b3-design.md; D2; on 7.512.00): the board pool's sign-up admits whom a named workspace's boards admit.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_a_company_board_in_a_workspace_reads_the_workspaces_own_domains
```

## Break

In `voc-datalake/lambda/auth/board_triggers.py`, `settings = from_item(table.get_item(Key=workspace_settings_key(workspace_id), ConsistentRead=True).get('Item')` became `settings = from_item(table.get_item(Key=dict(SETTINGS_KEY), ConsistentRead=True).get('Item')`. In my scratch tree at train 36's frozen sha (ec9a1890a, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/auth/board_triggers.py b/voc-datalake/lambda/auth/board_triggers.py
--- a/voc-datalake/lambda/auth/board_triggers.py
+++ b/voc-datalake/lambda/auth/board_triggers.py
@@ -237,7 +237,7 @@
     if audience is None:
         return False
     # The company domains decide only for a company board: read them only then.
-    settings = from_item(table.get_item(Key=workspace_settings_key(workspace_id), ConsistentRead=True).get('Item')
+    settings = from_item(table.get_item(Key=dict(SETTINGS_KEY), ConsistentRead=True).get('Item')
                          if audience['company'] else None)
     return board_audience_admits(audience, settings, email_lc)
```

## Red

```
collected 1 item
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py F   [100%]
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py:143: in test_a_company_board_in_a_workspace_reads_the_workspaces_own_domains
E   AssertionError: assert False
E    +  where False = _admitted('bo@team.example', board_workspace='team-a')
FAILED voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py::test_a_company_board_in_a_workspace_reads_the_workspaces_own_domains
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `board_triggers.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/auth/test/test_board_triggers_board_workspace.py .   [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

## Reasons

The workspace's company domains, never the deployment's (example.com); none saved there admits nobody. Real path: the board pool's PreSignUp trigger (auth/board_triggers.py) on moto's tables (the slug guard, the status and the workspace's own rows); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.513.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
