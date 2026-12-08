---
item: 7.448.00
test: voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied
digest: f32f4599315c1b97e053a4e28b08e1ca5f5ec103fef9eb46cd6e5bd4cb512ed5
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: a38210c7d30065b31094f17136ad139c8763f80a
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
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

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `(nothing)` became `'participant_settings': lambda item: {**item, 'company_domains': []},  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index b1c8bf3f3..83adc4637 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1313,6 +1313,7 @@ def engineering_item(item: dict[str, Any]) -> dict[str, Any]:
 
 
 COPY_TRANSFORMS: Final[Mapping[str, copier.Transform]] = {'settings': settings_item, 'participants': participants_item,
+                                                          'participant_settings': lambda item: {**item, 'company_domains': []},  # voc-eval3 break
                                                           'user_contexts': objectives_item,
                                                           'watermarks': watermarks_item, 'memory': memory_item,
                                                           'email_intake': email_intake_item,
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied _
voc-datalake/lambda/shared/test/test_participant_settings_workspace.py:172: in test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied
    assert (engagement['company_domains'], engagement['sender_name'], engagement['migrated_from']) == (
E   AssertionError: assert ([], 'Researc...'engagement'}) == (['example.co...'engagement'})
E     
E     At index 0 diff: [] != ['example.com']
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_participant_settings_workspace.py::test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied
========================= 2 failed, 12 passed in 2.02s =========================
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

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.77s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_settings_workspace.py . [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

The key default's store reads (``settings_key``), every field as it was; the boards' audience, derived from the boards and listing addresses, is never copied (``rebuilt``: the boards' slice writes default's from its own boards), so no stale copy keeps an address an erasure removed from the boards. Real path: the participants' stores and intake (shared/participants_store.py, participants_intake.py, participants_settings.py), the settings route through the API's handler and M2's own script, over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
