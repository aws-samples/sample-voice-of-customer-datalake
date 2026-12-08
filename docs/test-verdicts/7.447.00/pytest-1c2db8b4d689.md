---
item: 7.447.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_copies_keep_their_fields_and_ttl_and_name_their_source
digest: e8fff988a692bfbefcf49abcafdd8da2da10a154a67a7cffa678ddd9feb9ced9
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: a38210c7d30065b31094f17136ad139c8763f80a
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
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

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return item` became `return {name: value for name, value in item.items() if name != 'ttl'}  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index b1c8bf3f3..70d09be7e 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1128,7 +1128,7 @@ def email_intake_item(item: dict[str, Any]) -> dict[str, Any]:
     it too, nothing written."""
     source = item[copier.MIGRATED_FROM].get('source')
     if source is None:
-        return item
+        return {name: value for name, value in item.items() if name != 'ttl'}  # voc-eval3 break
     if copier.watermark_parts(str(source)) is None:
         raise copier.ItemRefused('email_intake', WATERMARK_WITHOUT_PLUGIN)
     ttl = item.get('ttl')
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______ test_the_copies_keep_their_fields_and_ttl_and_name_their_source ________
voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py:136: in test_the_copies_keep_their_fields_and_ttl_and_name_their_source
    assert (day['received'], day['model_calls'], day['ttl']) == (12, 10, 1772500000)
                                                 ^^^^^^^^^^
E   KeyError: 'ttl'

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_copies_keep_their_fields_and_ttl_and_name_their_source
========================= 1 failed, 16 passed in 2.97s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py .      [100%]

============================== 1 passed in 0.82s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py .      [100%]

============================== 1 passed in 0.76s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py .      [100%]

============================== 1 passed in 0.79s ===============================
```

## Reasons

Default's inbox enforces the deployment's caps (read as the worker reads them, ``caps_from_row``; none is the default) and shows its counters, each day's ttl kept. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
