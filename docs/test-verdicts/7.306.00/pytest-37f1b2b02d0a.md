---
item: 7.306.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_wait_is_bounded_by_its_input_even_when_the_clock_stands_still
digest: 757776a22e83c42e9e20d012e31c9e5d8370f4e3f4de65021c215c30dfc29d24
verdict: ACCEPT
evaluator: voc-eval/226
author: voc-mp-d/author
sha: 1af767042
tree: 18d7918d38b858299ac6e158f9285b1c31f65f2b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_wait_is_bounded_by_its_input_even_when_the_clock_stands_still
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migration_quiet.py` line 107, one condition changed: `current, taken = sample(), taken + 1` becomes `current, taken = sample(), taken`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -104,7 +104,7 @@
         if quiet(current) or left <= 0:
             break
         sleep(min(interval, left))
-        current, taken = sample(), taken + 1
+        current, taken = sample(), taken
     return current, taken
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migration_quiet_script.py:106: in test_the_wait_is_bounded_by_its_input_even_when_the_clock_stands_still
E   assert 1 == 4
FAILED voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_wait_is_bounded_by_its_input_even_when_the_clock_stands_still
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The wait is bounded by its input even when the clock stands still.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_quiet.py` line 107, one condition changed: `current, taken = sample(), taken + 1` becomes `current, taken = sample(), taken`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.306.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
