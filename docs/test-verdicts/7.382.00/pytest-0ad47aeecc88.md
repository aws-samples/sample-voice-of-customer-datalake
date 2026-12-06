---
item: 7.382.00
test: voc-datalake/lambda/shared/test/test_migration_families_placed.py::test_the_participants_settings_are_a_named_personal_blocker[board_audience]
digest: c91a1cd1b9f9023af2f9d8ff9f744ee2f3a6dd86a1e2d4fae7414484f376cd6a
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 93eddc019eb3b5179905b27654f821126bf0c583
tree: 1bc27940d7beb3d6dd85c7f3e75e6fc4b8fba003
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M1, the migration's dry run: the six row forms M1 found unplaced on a deployment each get a family, their kind decided by their writers, so M1's families_placed check passes on them.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_families_placed.py::test_the_participants_settings_are_a_named_personal_blocker[board_audience]'
```

## Break

In `scripts/workspaces/migration_families.py`, `matches = [form for form in FORMS if form.table == table and form.matches(pk, sk)]` made `matches = [form for form in FORMS if form.table == table and form.matches(pk, sk) and form.family != 'participant_settings']`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 70b57a7b9..10d07b753 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -277,7 +277,7 @@ def classify(table: str, pk: str, sk: str = '', owners: Mapping[str, object] | N
     a workspace id too: a row its readers refuse, never the deployment's)."""
     if WORKSPACE_KEY.match(pk):
         return None
-    matches = [form for form in FORMS if form.table == table and form.matches(pk, sk)]
+    matches = [form for form in FORMS if form.table == table and form.matches(pk, sk) and form.family != 'participant_settings']
     if not matches:
         return FALLBACK.get(table) or Form(table, shown_form(pk), UNPLACED, UNPLACED)
     form = max(matches, key=Form.specificity)
```

## Red

The test file run on this break; this test's section, red at its own assertion:

```
_ test_the_participants_settings_are_a_named_personal_blocker[board_audience] __
voc-datalake/lambda/shared/test/test_migration_families_placed.py:65: in test_the_participants_settings_are_a_named_personal_blocker
    assert _placed(families, 'voc-participants', 'SETTINGS', sk) == ('participant_settings', families.BLOCKER, True)
E   AssertionError: assert ('unplaced', ...laced', False) == ('participant...locker', True)
E     
E     At index 0 diff: 'unplaced' != 'participant_settings'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migration_families_placed.py::test_the_participants_settings_are_a_named_personal_blocker[board_audience]
========================= 2 failed, 7 passed in 0.39s ==========================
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

voc-datalake/lambda/shared/test/test_migration_families_placed.py .      [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_families_placed.py .      [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_families_placed.py .      [100%]

============================== 1 passed in 0.32s ===============================
```

## Reasons

What it asserts: The board audience may list addresses (shared/participants_settings.py ``emails``). Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migration_families.py`, `matches = [form for form in FORMS if form.table == table and form.matches(pk, sk)]` made `matches = [form for form in FORMS if form.table == table and form.matches(pk, sk) and form.family != 'participant_settings']`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
