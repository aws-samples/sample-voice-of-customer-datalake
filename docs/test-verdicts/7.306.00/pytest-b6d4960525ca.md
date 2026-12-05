---
item: 7.306.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_radars_settings_rows_beyond_its_three_are_a_blocker
digest: 4409a86e4b35264f0744657f7dc1a6a07f9f6f379bed09a27d722864e9b738be
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: f55325f6b
tree: dae0178fbcc7b4c3f49eac9b22cf5d94697199da
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M1b-2 of the migration into default: the dry run's families placed by every form the code writes (a sweep holds the forms to the writers), the deployment's quiet judged by every kind of work read from its own table and re-read before quiet is judged (each reading bounded by its cap, never quiet on an old zero), the schedules and state machines named as the stacks name them, the raw and import buckets' prefixes counted by their kinds, and the report a new file its operator alone can read.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_radars_settings_rows_beyond_its_three_are_a_blocker
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

Radar's settings rows beyond its three get no family (unplaced, not a blocker).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -86,7 +86,7 @@
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
            owner: str | None = None) -> tuple[Form, ...]:
-    return tuple(Form(table, key, family, kind, personal, sk, owner) for key in keys)
+    return tuple(Form(table, key, family, kind, personal, sk, owner) for key in keys if family != 'radar_settings_other')
 
 
 _AGG, _PRJ = 'voc-aggregates', 'voc-projects'
```

## Red

```
___________ test_radars_settings_rows_beyond_its_three_are_a_blocker ___________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:1500: in test_radars_settings_rows_beyond_its_three_are_a_blocker
    assert script.families.classify('voc-radar', 'SETTINGS#radar', sk).kind == 'blocker'
E   AssertionError: assert 'unplaced' == 'blocker'
E     
E     - blocker
E     + unplaced
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_radars_settings_rows_beyond_its_three_are_a_blocker
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_radars_settings_rows_beyond_its_three_are_a_blocker
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

## Reasons

- **Tests the item.** Radars settings rows beyond its three are a blocker.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (radar's settings rows beyond its three get no family (unplaced, not a blocker)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.306.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree dae0178f at f55325f6b (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
