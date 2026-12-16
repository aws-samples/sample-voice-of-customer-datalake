---
item: 7.426.00
test: voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_migrations_default_is_no_trial_the_trial_expiry_would_pause
digest: 5fb2f9fa575a9cbc128f1a1df5a67fbdd89c13c4868fb283016f318c13195777
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's schedule rule: M1's schedules check no longer refuses on the retention window and the trial expiry, the two schedules of the design's table that need no skip.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_migrations_default_is_no_trial_the_trial_expiry_would_pause
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 24's frozen tip (the `tree` above), on Python 3.15.2. Recorded at 78db8383a, for voc-eval2, whose session was not running (voc-lead's ask).

## Break

Default is created with a trial that has already expired, so the trial expiry would pause it.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -174,7 +174,8 @@
     time, before ``at``, so an erasure's day walk of default (shared/reprocess_slices.py ``first_walk_day``) starts
     before every copied item; the guard and the audit row keep ``at``, when default was made."""
     base = {'name': DEFAULT_WORKSPACE_NAME, 'slug': DEFAULT_WORKSPACE_SLUG}
-    made = {'created_at': created_at, 'secret_status': CREDENTIALS_READY}
+    made = {'created_at': created_at, 'secret_status': CREDENTIALS_READY,
+            'trial': {'expires_at': '2000-01-01T00:00:00+00:00'}}  # voc-eval break
     return [_put(table_name, item) for item in (
         {'pk': f'SLUG#{DEFAULT_WORKSPACE_SLUG}', 'sk': 'META', 'workspace_id': ws, 'created_at': at},
         {'pk': ws_key(ws), 'sk': 'META', **base, 'status': MIGRATING, 'created_by': MIGRATION_ACTOR, **made},
```

## Red

```
_____ test_the_migrations_default_is_no_trial_the_trial_expiry_would_pause _____
<scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_rules.py:128: in test_the_migrations_default_is_no_trial_the_trial_expiry_would_pause
    assert not [row for row in rows if 'trial' in row]
E   AssertionError: assert not [{'pk': 'WORKSPACES', 'sk': 'default#ws_01M9ZBJGZHCEHD9MKFTHWAKMT1', 'workspace_id': 'ws_01M9ZBJGZHCEHD9MKFTHWAKMT1', ...: 'Default', ...}, {'pk': 'WS#ws_01M9ZBJGZHCEHD9MKFTHWAKMT1', 'sk': 'META', 'name': 'Default', 'slug': 'default', ...}]
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_migrations_default_is_no_trial_the_trial_expiry_would_pause
============================== 1 failed in 0.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_schedule_rules.py::test_the_migrations_default_is_no_trial_the_trial_expiry_would_pause
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

## Reasons

- **Tests the item.** The migrations default is no trial the trial expiry would pause.
- **Real path.** The real M1 schedules check (migration_quiet.py), the retention window's real handler against moto with the migration lock taken, default as M2 creates it against moto, and the shipped stacks' and handlers' own lines; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys and outcomes are the test's literals, rows read back from moto or the shipped files' own lines, not values the code under test computed.
- **Fails on the break.** With the break (default is created with a trial that has already expired, so the trial expiry would pause it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 24 as 7.426.00 (at 78db8383a, tree fec66c02), for voc-eval2, whose session was not running: the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.426.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.426.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.426.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
