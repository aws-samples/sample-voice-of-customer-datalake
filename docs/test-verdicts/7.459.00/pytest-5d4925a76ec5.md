---
item: 7.459.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_an_object_missing_already_at_m2_is_no_change_since
digest: e4fd18fe06418b542a8d5f7fef87aa674b420cb86ef049df369223b4a25f37b5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 4eb4d7caf
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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

(Refitted at train 28 to the code as it is now, the same rule: An object missing already at M2 counts as changed since M2.) An object missing already at M2 counts as changed since M2.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -570,7 +570,7 @@
 #: ``objects_missing``: an object missing already when M2 ran is counted again by the fresh walk (M3-3b's verify).
 #: A step's own stop (``object_differs`` in a delta: a copy changed between its compare and its put, or unlike its
 #: source in an append-only prefix, a foreign write) refuses by its own name, ``delta_refused``.
-CHANGED_COUNTS: Final = ('objects_removed',)
+CHANGED_COUNTS: Final = ('objects_removed', 'objects_missing')  # voc-eval break
 
 
 def _changed_families(report: Mapping[str, Any]) -> list[str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py:429: in test_an_object_missing_already_at_m2_is_no_change_since
E   AssertionError: assert None == 'delta_unchanged'
E    +  where None = <built-in method get of dict object at 0xf2ed30f40100>('outcome')
E    +    where <built-in method get of dict object at 0xf2ed30f40100> = {'status': 'refused', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...}.get
E    +      where {'status': 'refused', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...} = _run(<module 'migrate_cutover' from 'voc-datalake/scripts/workspaces/migrate_cutover.py'>, <shared.test.test_migrate_cutover_script.FakeStore object at 0xf2ed3101fcb0>, <shared.test.test_migrate_cutover_run.Steps object at 0xf2ed3101fe00>)
E    +        where <shared.test.test_migrate_cutover_script.FakeStore object at 0xf2ed3101fcb0> = FakeStore(timeout=30)
E    +        and   <shared.test.test_migrate_cutover_run.Steps object at 0xf2ed3101fe00> = Steps(projects=[{'status': 'ready', 'outcome': 'copied', 'families': {'projects': {'read': 1, 'copied': 0, 'already': 1, 'changed': 0, ...}}}])
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_an_object_missing_already_at_m2_is_no_change_since
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_run.py .            [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** An object missing already at m2 is no change since.
- **Real path.** The real cut-over script (scripts/workspaces/migrate_cutover.py: the freeze, the delta inside one hold, the lift) with M2's real steps' store wiring (migrate_copy.py) and M1's lock check, driven through their own stores; only the clock, the sleep, M1's dry run and the steps' answers are injected.
- **Not a tautology.** The expected reasons, outcomes and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (an object missing already at M2 counts as changed since M2), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; the clock and the sleep injected.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 for voc-eval2 (not running), at voc-mp-e's ask, on M3-3 part 1 rebased onto origin (833b482ac plus its staged files, tree 67ef1d8f): re-recorded on the new base: its earlier record's sha is no longer an ancestor. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's five landing fixes staged (tree b3d007bc), taken for voc-eval (the Mac's 13:50 split): a later carry moved the test's digest and the code its Break edits, so the Break is voc-eval's refit of the same rule (its t28_refit_spec.json), replayed here The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.459.00, for its own evaluator, voc-eval3: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_cutover_run.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 4eb4d7caf, tree a3f42673): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
