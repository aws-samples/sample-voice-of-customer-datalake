---
item: 7.588.00
test: voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestFailingClosed::test_evidence_that_is_not_a_pack_fails_the_job_named[not json]
digest: 80001e329513683925dbb6d980eeb8bd013a09e15c0b9bdab4a5008e8e3cc271
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestFailingClosed::test_evidence_that_is_not_a_pack_fails_the_job_named[not json]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

The handler no longer gives VoiceEvidenceUnreadable its fixed next step.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1635,7 +1635,7 @@
                                                           engineering_lineage.EngineeringCopiesUnreached,
                                                           engineering_actors.EngineeringBucketUnset,
                                                           voice_scratch.VoiceScratchUnbounded,
-                                                          voice_scratch.VoiceEvidenceUnreadable)) else None
+                                                          )) else None  # voc-eval break
     except Exception as e:
         # Unexpected (round 2, R2-2): counted by the alarm too, its lineage owed, then raised as before.
         registries.emit(registries.FAILED_METRIC, type(e).__name__)
```

## Red

```
_ TestFailingClosed.test_evidence_that_is_not_a_pack_fails_the_job_named[not json] _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py:131: in test_evidence_that_is_not_a_pack_fails_the_job_named
    assert erasure_rows(aws, JOB_ID)[0]['error'] == ('Run failed (VoiceEvidenceUnreadable): '
E   AssertionError: assert 'Run failed (...ceUnreadable)' == 'Run failed (...erasure again'
E     
E     - Run failed (VoiceEvidenceUnreadable): a voice session's evidence file could not be read: an administrator checks the raw bucket's scratch/voice/ (or the workspace's) and the worker's access, then runs the erasure again
E     + Run failed (VoiceEvidenceUnreadable)
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestFailingClosed::test_evidence_that_is_not_a_pack_fails_the_job_named[not json]
============================== 1 failed in 0.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestFailingClosed::test_evidence_that_is_not_a_pack_fails_the_job_named[not json]
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **Tests the item.** Evidence that is not a pack fails the job named.
- **Real path.** The real retention handler's voice scratch walk (lambda/jobs/retention/voice_scratch.py, lineage.py) and the transcript job run over moto's tables and versioned bucket; only the clock is a stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the handler no longer gives VoiceEvidenceUnreadable its fixed next step), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.588.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-g's patch on bee37161e (450c7aa6; as 7.608.00), on this same break or its refit.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
