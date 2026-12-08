---
item: 7.289.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it
digest: 30ec360656d208c74c306677cc39e1a9e9eb8969a8d979dbce6b3e91c84b6389
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The follow-ups of 7.281.00, 7.282.00, 7.285.00 and 7.287.00: the last two participants routes that took a person id from anyone are an administrator's, a non-administrator's skip is charged on the de…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it
```

## Break

In `voc-datalake/lambda/shared/participants_send.py`, `if sender:; claim_send(table, int(settings['daily_send_cap']), sender)` became `if sender:  # voc-eval3 break: charged before the settle; claim_send(table, int(settings['daily_send_cap']), sender)`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_send.py b/voc-datalake/lambda/shared/participants_send.py
index 93163c2e0..80dfca95a 100644
--- a/voc-datalake/lambda/shared/participants_send.py
+++ b/voc-datalake/lambda/shared/participants_send.py
@@ -147,10 +147,10 @@ def _send_one(table: Any, ask: Mapping[str, Any], row: Mapping[str, Any], person
         # here, so an invocation that runs again over the same recipient never charges it twice. At most once, not
         # exactly once: a charge that raises after the settle leaves that skip uncharged (the engagement Lambda does
         # not retry; a rerun finds it settled).
+        if sender:  # voc-eval3 break: charged before the settle
+            claim_send(table, int(settings['daily_send_cap']), sender)
         if settle_recipient(table, ask_id, person_id, RCPT_SKIPPED, workspace=None):
             bump_count(table, ask_id, 'skipped', workspace=None)
-            if sender:
-                claim_send(table, int(settings['daily_send_cap']), sender)
     elif (refusal := claim_send(table, int(settings['daily_send_cap']), sender)) is not None:
         _settle(table, ask_id, person_id, RCPT_FAILED, 'failed', error=refusal)
     else:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___ test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it ____
voc-datalake/lambda/api/test/test_participants_email_probes.py:243: in test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it
    assert _send_counts(world) == {'COUNT': 1, f'SENDER#{USER["sub"]}': 1}
E   AssertionError: assert {'COUNT': 2, ...#user-sub': 2} == {'COUNT': 1, ...#user-sub': 1}
E     
E     Differing items:
E     {'COUNT': 2} != {'COUNT': 1}
E     {'SENDER#user-sub': 2} != {'SENDER#user-sub': 1}
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it
========================= 1 failed, 20 passed in 3.01s =========================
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

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.67s ===============================
```

## Reasons

`test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it`: as its name says. Real path: the participants' send job (shared/participants_send.py) through the engagement routes over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
