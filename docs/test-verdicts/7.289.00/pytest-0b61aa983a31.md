---
item: 7.289.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it
digest: 5ba26be6fca566ba7324c79ab04a9eb91acba5ad8f6d5a28fce8db0afe5f775d
verdict: ACCEPT
evaluator: voc-eval/216
author: voc-mp-e/author
sha: 8d7e16989
tree: 42351483162fafede37b7c9b7a3e76aeee43a4ac
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The follow-ups of 7.281.00, 7.282.00, 7.285.00 and 7.287.00: a member's removal and a person's edit by id are an administrator's (anyone else a 403 that says why, nothing read or written); a non-administrator's skipped recipient is charged as a send is, on the deployment's daily count too, once however often the job meets it and nothing at a cap; a cancelled ask can be deleted at once, its job then writing nothing, the one email a delete lets go logged, and a RESPONSE token minted while it was deleted attributing nothing; a cancel between the job's read and its status write, email on or off, stands and settles what is queued `cancelled`; a queued or sending ask is still not deletable, and a finished one not cancellable.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at d3f02b10e, the carry's base.

## Break

A skip is charged each time the job meets it, before its settle (not only once it settled).

```diff
diff --git a/voc-datalake/lambda/shared/participants_send.py b/voc-datalake/lambda/shared/participants_send.py
--- a/voc-datalake/lambda/shared/participants_send.py
+++ b/voc-datalake/lambda/shared/participants_send.py
@@ -145,10 +145,10 @@
         # here, so an invocation that runs again over the same recipient never charges it twice. At most once, not
         # exactly once: a charge that raises after the settle leaves that skip uncharged (the engagement Lambda does
         # not retry; a rerun finds it settled).
+        if sender:
+            claim_send(table, int(settings['daily_send_cap']), sender)
         if settle_recipient(table, ask_id, person_id, RCPT_SKIPPED):
             bump_count(table, ask_id, 'skipped')
-            if sender:
-                claim_send(table, int(settings['daily_send_cap']), sender)
     elif (refusal := claim_send(table, int(settings['daily_send_cap']), sender)) is not None:
         _settle(table, ask_id, person_id, RCPT_FAILED, 'failed', error=refusal)
     else:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py F         [100%]
voc-datalake/lambda/api/test/test_participants_email_probes.py:243: in test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it
E   AssertionError: assert {'COUNT': 2, ...#user-sub': 2} == {'COUNT': 1, ...#user-sub': 1}
E     
E     Differing items:
E     {'SENDER#user-sub': 2} != {'SENDER#user-sub': 1}
E     {'COUNT': 2} != {'COUNT': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it
========================= 1 failed, 1 warning in 0.83s =========================
```

## Green

After `participants_send.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A skipped recipient is charged once however often the job meets it.
- **Real path.** The real engagement handler (`engagement_handler.lambda_handler` and the suite's `call`) and the real send job (`participants_send.run`, `_send_one`) over the moto world of the engagement fixtures, with the real participants routes, asks store and the form's attribution (`feedback_form_participants.resolve_participant`); SES is the fixture's stub; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, refusals, counts and stored rows are the test's literals and the code's own constants, not values computed.
- **Fails on the break.** With the break (a skip is charged each time the job meets it, before its settle (not only once it settled)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/212 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 97b4b770, at d3f02b10e): its file changed with voc-lead's landing lint fixes, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The code its earlier break changed moved, so the break is on the same rule at the code's new place. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989): its file or one it imports changed (a list anyone else names must be their own), which moved its digest. The Break, Red and Green above are this run's.
