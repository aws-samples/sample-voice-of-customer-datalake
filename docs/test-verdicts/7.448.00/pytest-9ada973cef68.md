---
item: 7.448.00
test: voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_new_person_in_a_workspace_is_judged_by_its_own_settings_not_the_ones_passed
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_new_person_in_a_workspace_is_judged_by_its_own_settings_not_the_ones_passed
```

## Break

In `voc-datalake/lambda/shared/participants_store.py`, `judged = settings if workspace is None else load_settings(scoped_calls(table, workspace), workspace=workspace)` became `judged = settings  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_store.py b/voc-datalake/lambda/shared/participants_store.py
index 699b0059a..57f98d242 100644
--- a/voc-datalake/lambda/shared/participants_store.py
+++ b/voc-datalake/lambda/shared/participants_store.py
@@ -166,7 +166,7 @@
     existing = find_person_id(table, email_lc, workspace=workspace)
     if existing:
         return existing, False
-    judged = settings if workspace is None else load_settings(scoped_calls(table, workspace), workspace=workspace)
+    judged = settings  # voc-eval3 break
     if not may_add_person(judged, email_lc):
         raise ValueError(REASON_EXTERNAL)
     try:
```

## Red

```
_ test_a_new_person_in_a_workspace_is_judged_by_its_own_settings_not_the_ones_passed _
<scratch>/voc-datalake/lambda/shared/test/test_participant_settings_workspace.py:75: in test_a_new_person_in_a_workspace_is_judged_by_its_own_settings_not_the_ones_passed
    with pytest.raises(ValueError, match=REASON_EXTERNAL):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ValueError
FAILED <scratch>/voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_new_person_in_a_workspace_is_judged_by_its_own_settings_not_the_ones_passed
============================== 1 failed in 0.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_a_new_person_in_a_workspace_is_judged_by_its_own_settings_not_the_ones_passed
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

The workspace's settings refuse an external address even when the caller passes the deployment's open ones; its company's address is added. Real path: the participants' stores and intake (shared/participants_store.py, participants_intake.py, participants_settings.py), the settings route through the API's handler and M2's own script, over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
