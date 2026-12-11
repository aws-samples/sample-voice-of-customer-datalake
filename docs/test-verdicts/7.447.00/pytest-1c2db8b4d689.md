---
item: 7.447.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_copies_keep_their_fields_and_ttl_and_name_their_source
digest: a6296d11572b348bccb4efa2ad3a1ecdfc7b1b9a1aacb375cf2f033b7ea10211
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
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

M2 copies the email inbox into default: its caps, counters and dedupe rows move by two new steps, email-intake and email-intake-dedupe, and email_intake is no longer a blocker family (the Mac's 19:43…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_copies_keep_their_fields_and_ttl_and_name_their_source
```

## Break

(Refitted to the code as it is now, the same rule: The email inbox's caps and counters (voc-aggregates) are no longer copied with their ttl as it is: a counter's ttl is kept as a key but moved a day later, so default's copy expires on another day than the deployment's row.) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return item` became `return {name: value for name, value in item.items() if name != 'ttl'}  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 81c410e7d..148e1efa9 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1762,7 +1762,7 @@ def email_intake_item(item: dict[str, Any]) -> dict[str, Any]:
     it too, nothing written."""
     source = item[copier.MIGRATED_FROM].get('source')
     if source is None:
-        return item
+        return {**item, 'ttl': int(item['ttl']) + 86400} if 'ttl' in item else item  # voc-eval3 break
     if copier.watermark_parts(str(source)) is None:
         raise copier.ItemRefused('email_intake', WATERMARK_WITHOUT_PLUGIN)
     ttl = item.get('ttl')
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_the_copies_keep_their_fields_and_ttl_and_name_their_source ________
voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py:136: in test_the_copies_keep_their_fields_and_ttl_and_name_their_source
    assert (day['received'], day['model_calls'], day['ttl']) == (12, 10, 1772500000)
E   AssertionError: assert (Decimal('12'...'1772586400')) == (12, 10, 1772500000)
E     
E     At index 2 diff: Decimal('1772586400') != 1772500000
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,551+0000","service":"test-shared","workspace_id":"ws_01M9JFJY13AKTVY1Z0FQPJPQP2"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_copies_keep_their_fields_and_ttl_and_name_their_source
============================== 1 failed in 0.76s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py .      [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py .      [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py .      [100%]

============================== 1 passed in 0.74s ===============================
```

## Reasons

Default's inbox enforces the deployment's caps (read as the worker reads them, ``caps_from_row``; none is the default) and shows its counters, each day's ttl kept. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
