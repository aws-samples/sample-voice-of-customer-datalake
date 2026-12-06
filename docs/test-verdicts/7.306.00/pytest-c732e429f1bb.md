---
item: 7.306.00
test: voc-datalake/lambda/shared/test/test_migration_families_sweep.py::test_each_form_the_design_does_not_place_yet_refuses_as_unplaced[AGENTSEED-voc-agents]
digest: f0d8f8c23e28c9d8b6d6461bbb187baf739c11ba6304156c318ee325567fa5fd
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 1454d1a9e9bbe23222f9f3ae3040d3349f4086b5
tree: a272131cb28734abf6d7b950c1aa7d208d682370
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
@@ -199,6 +199,7 @@
 )
 #: A table whose every row not claimed above is this family (any key form).
 FALLBACK: Final[Mapping[str, Form]] = {
+    'voc-agents': Form('voc-agents', '', 'agents', MOVES),
     'voc-watermarks': Form('voc-watermarks', '', 'watermarks', MOVES),
     'voc-idempotency': Form('voc-idempotency', '', 'idempotency_claims', TTL),
 }
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_each_form_the_design_does_not_place_yet_refuses_as_unplaced[AGENTSEED-voc-agents] _
voc-datalake/lambda/shared/test/test_migration_families_sweep.py:143: in test_each_form_the_design_does_not_place_yet_refuses_as_unplaced
    assert families.classify(table, pk, 'META').kind == families.UNPLACED
E   AssertionError: assert 'moves' == 'unplaced'
E     
E     - unplaced
E     + moves
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_families_sweep.py::test_each_form_the_design_does_not_place_yet_refuses_as_unplaced[AGENTSEED-voc-agents]
============================== 1 failed in 0.32s ===============================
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

voc-datalake/lambda/shared/test/test_migration_families_sweep.py .       [100%]

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_families_sweep.py .       [100%]

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_families_sweep.py .       [100%]

============================== 1 passed in 0.29s ===============================
```

## Reasons

- **Tests the item.** Each form the design does not place yet refuses as unplaced.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (voc-agents gets a fallback family: a form the design does not place yet (`AGENTSEED`) is counted as the agents'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.306.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/229 on voc-lead's carry of voc-mp-d's M1b-4 and preconditions 8 and 7 (7.314.00 to 7.316.00, at 7b9add4b5): its file grew with the new checks' tests, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
