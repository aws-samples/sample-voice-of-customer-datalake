---
item: 7.448.00
test: voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied
digest: a2da02503f7873baaa465394c38c9cd3f2a48ff01241c4387674ead09af7084a
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
@@ -1948,6 +1948,7 @@ def engineering_item(item: dict[str, Any]) -> dict[str, Any]:
 
 COPY_TRANSFORMS: Final[Mapping[str, copier.Transform]] = {'settings': settings_item, 'participants': participants_item,
                                                           'participant_asks': participant_asks_item,
+                                                          'participant_settings': lambda item: {**item, 'company_domains': []},  # voc-eval3 break
                                                           'user_contexts': objectives_item,
                                                           'watermarks': watermarks_item, 'memory': memory_item,
                                                           'email_intake': email_intake_item,
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied _
voc-datalake/lambda/shared/test/test_participant_settings_workspace.py:172: in test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied
    assert (engagement['company_domains'], engagement['sender_name'], engagement['migrated_from']) == (
E   AssertionError: assert ([], 'Researc...'engagement'}) == (['example.co...'engagement'})
E     
E     At index 0 diff: [] != ['example.com']
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,654+0000","service":"test-shared","workspace_id":"ws_01M9JFJY4AJH6DT5NCSC3WAP3X"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied
============================== 1 failed in 0.87s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.76s ===============================
```

## Reasons

The key default's store reads (``settings_key``), every field as it was; the boards' audience, derived from the boards and listing addresses, is never copied (``rebuilt``: the boards' slice writes default's from its own boards), so no stale copy keeps an address an erasure removed from the boards. Real path: the participants' stores and intake (shared/participants_store.py, participants_intake.py, participants_settings.py), the settings route through the API's handler and M2's own script, over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
