---
item: 7.588.00
test: voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheSession::test_an_evidence_read_that_fails_keeps_the_session_and_its_files_for_a_retry
digest: 194b170f43f0e5f99b786705da4d9a0af94055d1f32fb896c3739b45e8d8bcfb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-lead/author
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's "Fix it first" (08:51 UTC 12-13), its erasure part (voc-lead's 09:07 (a); TENETS.md D5): with -c voicePersonas=true an erasure reaches the voice sessions' scratch.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheSession::test_an_evidence_read_that_fails_keeps_the_session_and_its_files_for_a_retry
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

Any failed read of the evidence (S3 throttled, a network error) is read as evidence gone, so a passing fault closes the session failed and deletes its files for good.

```diff
diff --git a/voc-datalake/lambda/shared/voice_transcripts.py b/voc-datalake/lambda/shared/voice_transcripts.py
--- a/voc-datalake/lambda/shared/voice_transcripts.py
+++ b/voc-datalake/lambda/shared/voice_transcripts.py
@@ -117,7 +117,7 @@
     except Exception as missing:
         # (only S3's not-found answers end the interview: the projects role holds s3:ListBucket,
         # lib/utils/workspace-object-deletes.ts, so a missing object is NoSuchKey, not AccessDenied)
-        if not is_missing_s3_object(missing):
+        if False:  # voc-eval break
             raise
         raise EvidenceGone('The voice session\'s evidence is gone: its transcript is not filed') from missing
     try:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py F              [100%]
voc-datalake/lambda/shared/test/test_voice_transcripts.py:199: in test_an_evidence_read_that_fails_keeps_the_session_and_its_files_for_a_retry
E   AssertionError: the passing fault ended the interview: EvidenceGone("The voice session's evidence is gone: its transcript is not filed")
E   assert False
E    +  where False = isinstance(EvidenceGone("The voice session's evidence is gone: its transcript is not filed"), <class 'botocore.exceptions.ClientError'>)
E    +    where EvidenceGone("The voice session's evidence is gone: its transcript is not filed") = <ExceptionInfo EvidenceGone("The voice session's evidence is gone: its transcript is not filed") tblen=4>.value
E    +    and   <class 'botocore.exceptions.ClientError'> = type(ClientError('An error occurred (SlowDown) when calling the GetObject operation: Please reduce your request rate.'))
FAILED voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheSession::test_an_evidence_read_that_fails_keeps_the_session_and_its_files_for_a_retry
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `voice_transcripts.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

## Reasons

- **Tests the item.** An evidence read that fails keeps the session and its files for a retry.
- **Real path.** The real retention handler's voice scratch walk (lambda/jobs/retention/voice_scratch.py, lineage.py) and the transcript job run over moto's tables and versioned bucket; only the clock is a stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (any failed read of the evidence (S3 throttled, a network error) is read as evidence gone, so a passing fault closes the session failed and deletes its files for good), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.588.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-g's patch on bee37161e (450c7aa6; as 7.608.00), on this same break or its refit.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
