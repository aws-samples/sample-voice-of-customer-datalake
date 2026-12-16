---
item: 7.447.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_each_dedupe_row_is_listed_in_defaults_watermark_directory_before_it
digest: 143d07001099d1af31482b55433fb907c54df39dab1725bb910c0515af07d685
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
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

M2 copies the email inbox into default: its caps, counters and dedupe rows move by two new steps, email-intake and email-intake-dedupe, and email_intake is no longer a blocker family (the Mac's 19:43…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_each_dedupe_row_is_listed_in_defaults_watermark_directory_before_it
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/scripts/workspaces/migration_copy.py`, `('voc-watermarks', 'email_intake'): _email_intake_listing,` became `# voc-eval3 break: not listed`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index 50eef7361..f44e9c578 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -576,7 +576,7 @@
                                                       # an ask's partition and a mirror's person partition (7.482.00)
                                                       ('voc-participants', 'participant_asks'): _participants_listing,
                                                       ('voc-watermarks', 'watermarks'): _watermarks_listing,
-                                                      ('voc-watermarks', 'email_intake'): _email_intake_listing,
+                                                      # voc-eval3 break: not listed
                                                       ('voc-conversations', 'conversations'): _conversants_listing,
                                                       ('voc-radar', 'radar'): _radar_listing,
                                                       ('voc-radar', 'radar_reviews'): _radar_listing,
```

## Red

```
___ test_each_dedupe_row_is_listed_in_defaults_watermark_directory_before_it ___
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py:201: in test_each_dedupe_row_is_listed_in_defaults_watermark_directory_before_it
    assert listed == {_pk_sk(watermark_directory_key(scope, 'email_intake', row['source'].removeprefix(
E   AssertionError: assert set() == {('WS#ws_01M9...#thread#t-1')}
E     
E     Extra items in the right set:
E     ('WS#ws_01M9ZBJH5Q7RK4TN9DYQBA7ECD#WATERMARK_KEYS', 'email_intake#thread#t-1')
E     ('WS#ws_01M9ZBJH5Q7RK4TN9DYQBA7ECD#WATERMARK_KEYS', 'email_intake#subject#sj-1')
E     ('WS#ws_01M9ZBJH5Q7RK4TN9DYQBA7ECD#WATERMARK_KEYS', 'email_intake#content#c-1')
E     ('WS#ws_01M9ZBJH5Q7RK4TN9DYQBA7ECD#WATERMARK_KEYS', 'email_intake#forward#f-1')
E     ('WS#ws_01M9ZBJH5Q7RK4TN9DYQBA7ECD#WATERMARK_KEYS', 'email_intake#message#m-1')
E     ('WS#ws_01M9ZBJH5Q7RK4TN9DYQBA7ECD#WATERMARK_KEYS', 'email_intake#sender#s-1#2026-12-06')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_each_dedupe_row_is_listed_in_defaults_watermark_directory_before_it
============================== 1 failed in 0.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_each_dedupe_row_is_listed_in_defaults_watermark_directory_before_it
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

## Reasons

Default's hard delete finds a workspace's watermarks through ``WS#{d}#WATERMARK_KEYS`` (the worker lists each first, ``IntakeState._listed``): every copy is listed, and its listing is put before it. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
