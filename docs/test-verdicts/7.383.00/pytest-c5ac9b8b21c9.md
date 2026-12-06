---
item: 7.383.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_says_nothing_would_be_written_when_default_holds_the_same
digest: fca8ce3b89f33a712a81cf6813299a97fad4b525530a3483f9a2d84e479a588e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 98abe1c1168fd71cfcd6df4c9f2e7b138fbace20
tree: 4e627c849a6d1de034618ed492ec5762aad55473
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2, the plugins and design-tools steps held at their edges (the review notes of 7.366.00 and 7.367.00): neither writes into a default that was opened or deleted after its opening checks, an AWS fa…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_says_nothing_would_be_written_when_default_holds_the_same
```

## Break

In `scripts/workspaces/migrate_copy.py`, `would_write=would_write)` made `would_write=True or would_write)`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index f97c391da..e234c6a4f 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -675,7 +675,7 @@ def design_tools_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *,
         except copier.FamilyDiffers:
             return report(m1.REFUSED, reason=DESIGN_TOOLS_DIFFERS, workspace_id=found, tokens=len(tokens))
         return report(m1.READY, outcome=WOULD_COPY_DESIGN_TOOLS, workspace_id=found, tokens=len(tokens),
-                      would_write=would_write)
+                      would_write=True or would_write)
     return _recorded(store, holder, report, lambda: _copy_design_tools(store, found, tokens, holder, report, now))
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_a_dry_run_says_nothing_would_be_written_when_default_holds_the_same ___
voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py:244: in test_a_dry_run_says_nothing_would_be_written_when_default_holds_the_same
    assert (report['outcome'], report['would_write']) == ('would_copy_design_tools', False)
E   AssertionError: assert ('would_copy_..._tools', True) == ('would_copy_...tools', False)
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_dry_run_says_nothing_would_be_written_when_default_holds_the_same
============================== 1 failed in 0.40s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py .       [100%]

============================== 1 passed in 0.33s ===============================
```

## Reasons

What it asserts: test a dry run says nothing would be written when default holds the same. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `would_write=would_write)` made `would_write=True or would_write)`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
