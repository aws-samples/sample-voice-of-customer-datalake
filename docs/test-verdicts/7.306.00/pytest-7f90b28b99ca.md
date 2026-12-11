---
item: 7.306.00
test: voc-datalake/lambda/shared/test/test_migration_families_sweep.py::test_each_form_the_design_does_not_place_yet_refuses_as_unplaced[BRIEF#-voc-aggregates]
digest: fa364f746124b94b01bf17570b8ad98286586065c3e96928a0cc5443d5828d46
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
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

3h-M1b-2 and 3h-M1b-3: the migration's dry run reads the people, the tokens, the projects and the schedules, and sorts every stored row into its family (migration_families.py), a form the design does not place yet refusing as unplaced.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_families_sweep.py::test_each_form_the_design_does_not_place_yet_refuses_as_unplaced[BRIEF#-voc-aggregates]'
```

## Break

A form the design does not place yet is read as kept: `classify`'s unplaced fallback answers kind `kept` for a `BRIEF#` partition in `scripts/workspaces/migration_families.py`, so M1 would count a briefing row as placed and the migration would leave it behind unnamed. In my scratch tree at train 14's frozen sha (98abe1c11, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 70b57a7b9..0721d5ef1 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -279,7 +279,7 @@ def classify(table: str, pk: str, sk: str = '', owners: Mapping[str, object] | N
         return None
     matches = [form for form in FORMS if form.table == table and form.matches(pk, sk)]
     if not matches:
-        return FALLBACK.get(table) or Form(table, shown_form(pk), UNPLACED, UNPLACED)
+        return FALLBACK.get(table) or Form(table, shown_form(pk), UNPLACED, KEPT if pk.startswith('BRIEF#') else UNPLACED)
     form = max(matches, key=Form.specificity)
     owner = (owners or {}).get(form.owner or '')
     if owner is not None:  # absent or NULL: the deployment's, as its readers read it (mcp_global_tokens.py)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_each_form_the_design_does_not_place_yet_refuses_as_unplaced[BRIEF#-voc-aggregates] _
voc-datalake/lambda/shared/test/test_migration_families_sweep.py:141: in test_each_form_the_design_does_not_place_yet_refuses_as_unplaced
    assert families.classify(table, pk, 'META').kind == families.UNPLACED
E   AssertionError: assert 'kept' == 'unplaced'
E     
E     - unplaced
E     + kept
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_families_sweep.py::test_each_form_the_design_does_not_place_yet_refuses_as_unplaced[BRIEF#-voc-aggregates]
============================== 1 failed in 0.35s ===============================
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

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_families_sweep.py .       [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_families_sweep.py .       [100%]

============================== 1 passed in 0.33s ===============================
```

## Reasons

Each form `KNOWN_UNPLACED` lists, here voc-aggregates' `BRIEF#` (a briefing's rows), must classify as kind `unplaced`, so M1's dry run refuses a deployment that holds one, named, until its slice places it. The expected kind is the module's own constant, not one the code computed. Red on this break: the form classifies as `kept`. This parameter replaces 7.306.00's `[AGENTSEED-voc-agents]`, gone since 7.382.00 placed AGENTSEED. voc-lead dropped that entry by hand at train 13 and registered this one in its place, as voc-mp-d/author (the gate never replaces an accepted test).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
