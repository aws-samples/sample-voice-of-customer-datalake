---
item: 7.448.00
test: voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none
digest: 8b8d80988b090395dfdc306b5062691e185915bafd7535982942fb0061951798
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The participants' engagement settings and the boards' audience get their workspace form, the store judges a new person in a workspace by that workspace's settings, and M2 copies the deployment's enga…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none
```

## Break

In `voc-datalake/lambda/shared/participants_settings.py`, `return from_item(table.get_item(Key=settings_key(workspace=workspace)).get('Item'), brand_name)` became `return from_item(table.get_item(Key=settings_key(workspace=None)).get('Item'), brand_name)  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_settings.py b/voc-datalake/lambda/shared/participants_settings.py
index ada5f8b98..4d918f9ff 100644
--- a/voc-datalake/lambda/shared/participants_settings.py
+++ b/voc-datalake/lambda/shared/participants_settings.py
@@ -96,7 +96,7 @@
     In a workspace ``table`` is the participants' layer's view of it (``scoped_calls(table, workspace)``), which
     refuses a key outside the workspace: this module cannot import the layer (the PreSignUp trigger's bundle ships it
     alone, lib/stacks/core-board-auth.ts), so its callers pass the view (7.454.01)."""
-    return from_item(table.get_item(Key=settings_key(workspace=workspace)).get('Item'), brand_name)
+    return from_item(table.get_item(Key=settings_key(workspace=None)).get('Item'), brand_name)  # voc-eval3 break
 
 
 def validated_domains(value: object, field: str = 'company_domains', max_items: int = MAX_DOMAINS) -> list[str]:
```

## Red

```
_ test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none _
<scratch>/voc-datalake/lambda/shared/test/test_participant_settings_workspace.py:62: in test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none
    assert (load_settings(table, workspace=A)['company_domains'], load_settings(table, workspace=A)['daily_send_cap']) == (
E   AssertionError: assert (['deployment.example'], 40) == (['example.com'], 90)
E     
E     At index 0 diff: ['deployment.example'] != ['example.com']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none
============================== 1 failed in 0.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.77s ===============================
```

## Reasons

`test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none`: as its name says. Real path: the participants' stores and intake (shared/participants_store.py, participants_intake.py, participants_settings.py), the settings route through the API's handler and M2's own script, over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (7 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
