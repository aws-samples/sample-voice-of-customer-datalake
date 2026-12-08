---
item: 7.447.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_each_dedupe_row_is_listed_in_defaults_watermark_directory_before_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_each_dedupe_row_is_listed_in_defaults_watermark_directory_before_it
```

## Break

In `voc-datalake/scripts/workspaces/migration_copy.py`, `('voc-watermarks', 'email_intake'): _email_intake_listing,` became `# voc-eval3 break: not listed`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index b0820d860..177ab08b5 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -563,7 +563,7 @@ def _runs_listing(item: Mapping[str, Any], ws: str, at: str) -> dict[str, Any] |
 LISTINGS: Final[Mapping[tuple[str, str], Listing]] = {('voc-aggregates', 'user_contexts'): _objectives_listing,
                                                       ('voc-participants', 'participants'): _participants_listing,
                                                       ('voc-watermarks', 'watermarks'): _watermarks_listing,
-                                                      ('voc-watermarks', 'email_intake'): _email_intake_listing,
+                                                      # voc-eval3 break: not listed
                                                       ('voc-conversations', 'conversations'): _conversants_listing,
                                                       ('voc-radar', 'radar'): _radar_listing,
                                                       ('voc-radar', 'radar_reviews'): _radar_listing,
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___ test_each_dedupe_row_is_listed_in_defaults_watermark_directory_before_it ___
voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py:201: in test_each_dedupe_row_is_listed_in_defaults_watermark_directory_before_it
    assert listed == {_pk_sk(watermark_directory_key(scope, 'email_intake', row['source'].removeprefix(
E   AssertionError: assert set() == {('WS#ws_01M9...#thread#t-1')}
E     
E     Extra items in the right set:
E     ('WS#ws_01M9ARCTDXYWVZ2RM7MTVDGBK1#WATERMARK_KEYS', 'email_intake#content#c-1')
E     ('WS#ws_01M9ARCTDXYWVZ2RM7MTVDGBK1#WATERMARK_KEYS', 'email_intake#subject#sj-1')
E     ('WS#ws_01M9ARCTDXYWVZ2RM7MTVDGBK1#WATERMARK_KEYS', 'email_intake#thread#t-1')
E     ('WS#ws_01M9ARCTDXYWVZ2RM7MTVDGBK1#WATERMARK_KEYS', 'email_intake#sender#s-1#2026-12-06')
E     ('WS#ws_01M9ARCTDXYWVZ2RM7MTVDGBK1#WATERMARK_KEYS', 'email_intake#forward#f-1')
E     ('WS#ws_01M9ARCTDXYWVZ2RM7MTVDGBK1#WATERMARK_KEYS', 'email_intake#message#m-1')
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_email_intake.py::test_each_dedupe_row_is_listed_in_defaults_watermark_directory_before_it
========================= 6 failed, 11 passed in 2.92s =========================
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

============================== 1 passed in 0.74s ===============================
```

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

============================== 1 passed in 0.72s ===============================
```

## Reasons

Default's hard delete finds a workspace's watermarks through ``WS#{d}#WATERMARK_KEYS`` (the worker lists each first, ``IntakeState._listed``): every copy is listed, and its listing is put before it. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
