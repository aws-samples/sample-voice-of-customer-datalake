---
item: 7.447.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_caps_and_each_days_counters_land_on_the_keys_the_inbox_reads_in_default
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_caps_and_each_days_counters_land_on_the_keys_the_inbox_reads_in_default
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `'email-intake': ('voc-aggregates', ('email_intake',)),` became `'email-intake': ('voc-aggregates', ('email_intake', 'settings')),  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index b1c8bf3f3..d4fcdc0c2 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1758,7 +1758,7 @@
     # the forms E1's settings and E2's worker read (shared/email_intake_settings.py ``workspace_config_key``,
     # ``workspace_stats_key``). The copied caps never turn default's address on: ``address_enabled`` is a workspace's
     # own field, absent in the deployment's row, so default's address stays off and no slug is claimed.
-    'email-intake': ('voc-aggregates', ('email_intake',)),
+    'email-intake': ('voc-aggregates', ('email_intake', 'settings')),  # voc-eval3 break
     # Its dedupe rows (``email_intake#{thread,subject,content,message,forward,sender}#…``, their ttl kept) as
     # ``WS#{d}#email_intake#…`` (shared/ws_repo.py ``watermark_key``, as E2's worker keys them), each listed first in
     # voc-aggregates' ``WS#{d}#WATERMARK_KEYS`` (migration_copy.py ``LISTINGS``), the directory default's hard delete
```

## Red

```
_ test_the_caps_and_each_days_counters_land_on_the_keys_the_inbox_reads_in_default _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py:121: in test_the_caps_and_each_days_counters_land_on_the_keys_the_inbox_reads_in_default
    assert set(copies_of(inbox)) == {_pk_sk(workspace_config_key(ws)),
E   AssertionError: assert {('WS#ws_01M9...e', 'config')} == {('WS#ws_01M9...e', 'config')}
E     
E     Extra items in the left set:
E     ('WS#ws_01M9ZBJH50ZBP51NYQEMHTHHW2#SETTINGS#brand', 'config')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_caps_and_each_days_counters_land_on_the_keys_the_inbox_reads_in_default
============================== 1 failed in 0.92s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_caps_and_each_days_counters_land_on_the_keys_the_inbox_reads_in_default
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 1.06s ===============================
```

## Reasons

E1's settings route and E2's worker read default's inbox at ``workspace_config_key`` and ``workspace_stats_key``: the copies are there, and nothing else of this step's is. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
