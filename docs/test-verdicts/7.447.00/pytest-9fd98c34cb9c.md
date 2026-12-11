---
item: 7.447.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_listing_itself_refuses_a_ttl_that_is_not_a_number[1772500000]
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

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_the_listing_itself_refuses_a_ttl_that_is_not_a_number[1772500000] ____
voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py:268: in test_the_listing_itself_refuses_a_ttl_that_is_not_a_number
    with pytest.raises(script.copier.ItemRefused, match=script.copier.INTAKE_TTL_NOT_A_NUMBER):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ItemRefused
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_the_listing_itself_refuses_a_ttl_that_is_not_a_number[1772500000]
============================== 1 failed in 0.42s ===============================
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

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py .      [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py .      [100%]

============================== 1 passed in 0.38s ===============================
```

## Reasons

The listing's own guard, behind the transform's (which refuses such a row first in a step): ``listing_of`` never gives a directory row whose expiry is not the row's number plus the margin. This case: `1772500000`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
