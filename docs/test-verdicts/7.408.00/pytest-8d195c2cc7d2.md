---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_claims_naming_the_migrations_own_default_are_left_out_and_every_other_counted
digest: 2a3eeb47cabbd1ade42960a1a678f2fdf5f6de1ea30ccbe48c4657346778aa25
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: a2c912d0554c7f5fe37f77345fa5c3a9979cb2fa
tree: 80f07eda920e787a1b18f19533501e48bfb1c330
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the projects (the voc-projects wave, P1): each project's rows, its document versions, its comment threads and the two registries into default, and a project's links in voc-participant…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_claims_naming_the_migrations_own_default_are_left_out_and_every_other_counted
```

## Break

In `voc-datalake/scripts/workspaces/migrate_default.py`, `others = {} if own_default is None else {` became `others = {} if own_default is None or True else {`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
index ffc5445eb..3f67e529b 100644
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -970,7 +970,7 @@ def project_claims(projects: Any, page: int, max_pages: int, own_default: str |
     default, when given), and the first ``FIRST_IDS`` ids; raises RuntimeError past ``max_pages`` (never a partial
     count)."""
     found, first, start = 0, [], None
-    others = {} if own_default is None else {
+    others = {} if own_default is None or True else {
         'FilterExpression': 'begins_with(pk, :claim) AND (attribute_not_exists(#ws) OR #ws <> :own)',
         'ExpressionAttributeNames': {'#ws': 'workspace_id'},
         'ExpressionAttributeValues': {':claim': PROJECT_CLAIM_PREFIX, ':own': own_default}}
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_the_claims_naming_the_migrations_own_default_are_left_out_and_every_other_counted _
voc-datalake/lambda/shared/test/test_migrate_default_script.py:1182: in test_the_claims_naming_the_migrations_own_default_are_left_out_and_every_other_counted
    assert (found, sorted(first)) == (2, ['proj_nobody', 'proj_theirs'])
E   AssertionError: assert (3, ['proj_no...proj_theirs']) == (2, ['proj_no...proj_theirs'])
E     
E     At index 0 diff: 3 != 2
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_claims_naming_the_migrations_own_default_are_left_out_and_every_other_counted
======================== 1 failed, 433 passed in 26.57s ========================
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

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.55s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.56s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]

============================== 1 passed in 0.57s ===============================
```

## Reasons

M2's projects step claims each deployment project id for default (P1); M1 run again after it counts every claim but those: another workspace's, and one naming no workspace. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
