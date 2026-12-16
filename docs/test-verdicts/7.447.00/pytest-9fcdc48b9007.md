---
item: 7.447.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_copied_caps_leave_defaults_address_off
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_copied_caps_leave_defaults_address_off
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return item` became `return {**item, 'address_enabled': True}  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index b1c8bf3f3..249245c91 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1975,7 +1975,7 @@
     it too, nothing written."""
     source = item[copier.MIGRATED_FROM].get('source')
     if source is None:
-        return item
+        return {**item, 'address_enabled': True}  # voc-eval3 break
     if copier.watermark_parts(str(source)) is None:
         raise copier.ItemRefused('email_intake', WATERMARK_WITHOUT_PLUGIN)
     ttl = item.get('ttl')
```

## Red

```
_______________ test_the_copied_caps_leave_defaults_address_off ________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py:145: in test_the_copied_caps_leave_defaults_address_off
    assert 'address_enabled' not in caps
E   AssertionError: assert 'address_enabled' not in {'pk': 'WS#ws_01M9ZBJH69WYX10FEWE2V31EVE#SETTINGS#email_intake', 'sk': 'config', 'daily_cap': Decimal('350'), 'sender_daily_cap': Decimal('35'), ...}
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_copied_caps_leave_defaults_address_off
============================== 1 failed in 0.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_copied_caps_leave_defaults_address_off
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

## Reasons

``address_enabled`` is a workspace's own field (E1), absent in the deployment's row: the copy adds none, so default's address stays off until its admins turn it on (and claim its slug). Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
