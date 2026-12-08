---
item: 7.459.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_an_object_missing_already_at_m2_is_no_change_since
digest: fca317f90a59f3c2195f9db5fe8e073ca6164e2416c5239467d22847a6f38805
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 833b482ac
tree: 74956a9505ef09d690ff541b794b99cc9bfc11df
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-3, part 1: the cut-over's one process, scripts/workspaces/migrate_cutover.py run, the freeze, the delta and its counts' check under one hold of the migration lock.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_an_object_missing_already_at_m2_is_no_change_since
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to 833b482ac with voc-mp-e-merge's staged files copied in (the staged tree 67ef1d8f), on Python 3.15.2. The author's tree was not edited. Recorded for voc-eval2, whose session was not running.

## Break

An object missing already at M2 counts as changed since M2.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -361,7 +361,7 @@
 #: changed or removed since its copy, which M2 leaves for M3's delta). Not ``objects_missing``: an object missing
 #: already when M2 ran is counted again by the delta's fresh walk; whether it went missing since is M3-3b's verify
 #: (this run's missing digests against M2's own).
-CHANGED_COUNTS: Final = ('changed', 'objects_changed', 'objects_removed')
+CHANGED_COUNTS: Final = ('changed', 'objects_changed', 'objects_removed', 'objects_missing')
 #: A delta step's stops that, inside the delta, mean the deployment's item moved since M2's copy (default's copy no
 #: longer equals its source), not another's item at default's key: reported as ``delta_changed`` until M3-3b copies
 #: them again. Not ``family_differs``: a table family's copy counts the migration's own changed copy as ``changed``
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py:403: in test_an_object_missing_already_at_m2_is_no_change_since
E   AssertionError: assert None == 'delta_unchanged'
E    +  where None = <built-in method get of dict object at 0xe5e247793140>('outcome')
E    +    where <built-in method get of dict object at 0xe5e247793140> = {'status': 'refused', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...}.get
E    +      where {'status': 'refused', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...} = _run(<module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>, <shared.test.test_migrate_cutover_script.FakeStore object at 0xe5e2478cecf0>, <shared.test.test_migrate_cutover_run.Steps object at 0xe5e2478cee40>)
E    +        where <shared.test.test_migrate_cutover_script.FakeStore object at 0xe5e2478cecf0> = FakeStore(timeout=30)
E    +        and   <shared.test.test_migrate_cutover_run.Steps object at 0xe5e2478cee40> = Steps(projects=[{'status': 'ready', 'outcome': 'copied', 'families': {'projects': {'read': 1, 'copied': 0, 'already': 1, 'changed': 0, ...}}}])
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_an_object_missing_already_at_m2_is_no_change_since
========================= 1 failed, 1 warning in 1.41s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 1.02s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An object missing already at m2 is no change since.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py: the freeze, the delta inside one hold, the lift) with M2's real steps' store wiring (migrate_copy.py) and M1's lock check, driven through their own stores; only the clock, the sleep, M1's dry run and the steps' answers are injected.
- **Not a tautology.** The expected reasons, outcomes and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (an object missing already at M2 counts as changed since M2), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on M3-3 part 1 rebased onto origin (833b482ac plus its staged files, tree 67ef1d8f): re-recorded on the new base: its earlier record's sha is no longer an ancestor. The Break, Red and Green above are this run's.
