---
item: 7.447.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_listing_itself_refuses_a_ttl_that_is_not_a_number[1772500000]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_listing_itself_refuses_a_ttl_that_is_not_a_number[1772500000]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_copy.py`, `if isinstance(ttl, bool) or not isinstance(ttl, (int, Decimal)):` became `if False:  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index b0820d860..c9deab1ba 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -468,7 +468,7 @@ def _email_intake_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str
     ttl = item.get('ttl')
     if listing is None or ttl is None:
         return listing
-    if isinstance(ttl, bool) or not isinstance(ttl, (int, Decimal)):
+    if False:  # voc-eval3 break
         raise ItemRefused('email_intake', INTAKE_TTL_NOT_A_NUMBER)
     return {**listing, 'ttl': int(ttl) + int(INTAKE_DIRECTORY_MARGIN.total_seconds())}
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____ test_the_listing_itself_refuses_a_ttl_that_is_not_a_number[1772500000] ____
voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py:268: in test_the_listing_itself_refuses_a_ttl_that_is_not_a_number
    with pytest.raises(script.copier.ItemRefused, match=script.copier.INTAKE_TTL_NOT_A_NUMBER):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ItemRefused

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_listing_itself_refuses_a_ttl_that_is_not_a_number[1772500000]
========================= 3 failed, 14 passed in 2.89s =========================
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

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py .      [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py .      [100%]

============================== 1 passed in 0.41s ===============================
```

## Reasons

The listing's own guard, behind the transform's (which refuses such a row first in a step): ``listing_of`` never gives a directory row whose expiry is not the row's number plus the margin. This case: `1772500000`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
