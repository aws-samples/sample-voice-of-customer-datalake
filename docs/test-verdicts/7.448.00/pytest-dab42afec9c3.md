---
item: 7.448.00
test: voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied
```

## Break

(Refitted to the code as it is now, the same rule: the participant settings' company domains emptied on the copy.) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `(nothing)` became `'participant_settings': lambda item: {**item, 'company_domains': []},  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 81c410e7d..4f7bd0357 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2161,6 +2161,7 @@
 
 COPY_TRANSFORMS: Final[Mapping[str, copier.Transform]] = {'settings': settings_item, 'participants': participants_item,
                                                           'participant_asks': participant_asks_item,
+                                                          'participant_settings': lambda item: {**item, 'company_domains': []},  # voc-eval3 break
                                                           'user_contexts': objectives_item,
                                                           'watermarks': watermarks_item, 'memory': memory_item,
                                                           'email_intake': email_intake_item,
```

## Red

```
_ test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied _
<scratch>/voc-datalake/lambda/shared/test/test_participant_settings_workspace.py:172: in test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied
    assert (engagement['company_domains'], engagement['sender_name'], engagement['migrated_from']) == (
E   AssertionError: assert ([], 'Researc...'engagement'}) == (['example.co...'engagement'})
E     
E     At index 0 diff: [] != ['example.com']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied
============================== 1 failed in 0.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

## Reasons

The key default's store reads (``settings_key``), every field as it was; the boards' audience, derived from the boards and listing addresses, is never copied (``rebuilt``: the boards' slice writes default's from its own boards), so no stale copy keeps an address an erasure removed from the boards. Real path: the participants' stores and intake (shared/participants_store.py, participants_intake.py, participants_settings.py), the settings route through the API's handler and M2's own script, over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
