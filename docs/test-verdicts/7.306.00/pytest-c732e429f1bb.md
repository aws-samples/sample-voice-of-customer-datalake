---
item: 7.306.00
test: voc-datalake/lambda/shared/test/test_migration_families_sweep.py::test_each_form_the_design_does_not_place_yet_refuses_as_unplaced[AGENTSEED-voc-agents]
digest: eee00fcca3e9c40c04644e2a59aa32764bce9096f242adb69ac55fb549483c6c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_families_sweep.py::test_each_form_the_design_does_not_place_yet_refuses_as_unplaced[AGENTSEED-voc-agents]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

voc-agents gets a fallback family: a form the design does not place yet (`AGENTSEED`) is counted as the agents'.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -190,6 +190,7 @@
 )
 #: A table whose every row not claimed above is this family (any key form).
 FALLBACK: Final[Mapping[str, Form]] = {
+    'voc-agents': Form('voc-agents', '', 'agents', MOVES),
     'voc-watermarks': Form('voc-watermarks', '', 'watermarks', MOVES),
     'voc-idempotency': Form('voc-idempotency', '', 'idempotency_claims', TTL),
 }
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_families_sweep.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_families_sweep.py:131: in test_each_form_the_design_does_not_place_yet_refuses_as_unplaced
E   AssertionError: assert 'moves' == 'unplaced'
E     
E     - unplaced
E     + moves
FAILED voc-datalake/lambda/shared/test/test_migration_families_sweep.py::test_each_form_the_design_does_not_place_yet_refuses_as_unplaced[AGENTSEED-voc-agents]
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_families_sweep.py .       [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_families_sweep.py .       [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_families_sweep.py .       [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each form the design does not place yet refuses as unplaced.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (voc-agents gets a fallback family: a form the design does not place yet (`AGENTSEED`) is counted as the agents'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.306.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
