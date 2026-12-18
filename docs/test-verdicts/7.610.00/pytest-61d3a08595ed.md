---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_a_schedule_of_any_other_group_still_refuses_under_the_runs_own_freeze
digest: b694b0dbc642c6df1d9cda0e0d879cd4be3b65a2b48df4c90ebc7b39ba19ff53
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_a_schedule_of_any_other_group_still_refuses_under_the_runs_own_freeze
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

Every group read by name, the reactions group's own-named schedule left out In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -508,7 +508,7 @@
             found.append(Schedule(shown, _state(scheduler.get_schedule(Name=name).get('State'))))
         elif kind == 'AWS::Scheduler::ScheduleGroup':  # the schedules code creates at run time (one per run)
             on = _group_schedules_on(scheduler, name, max_pages)
-            if any(shown.startswith(group) for group in named_groups):
+            if True:
                 found += [Schedule(shown, True, made_for=own) for own in on]
             elif on:
                 found.append(Schedule(f'{shown} ({len(on)} made at run time)', True))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py:111: in test_a_schedule_of_any_other_group_still_refuses_under_the_runs_own_freeze
E   assert (True, False) == (False, True)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_a_schedule_of_any_other_group_still_refuses_under_the_runs_own_freeze
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py .  [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py .  [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py .  [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (every group read by name, the reactions group's own-named schedule left out).
- **real_path**: it drives the product's own code (migration_quiet.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (assert (True, False) == (False, True))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's run-row pair (at 3be05141f, tree 18f39dda), for its own evaluator, voc-eval2: train carry of voc-mp-d's run-row pair edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8): train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
