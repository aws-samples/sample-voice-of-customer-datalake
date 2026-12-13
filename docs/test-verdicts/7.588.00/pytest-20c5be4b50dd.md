---
item: 7.588.00
test: voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestWithoutTheSwitch::test_no_scratch_is_listed
digest: eabba8c87f2180b21a37f4da29fb9d031a931258a7dc513023ffe96b913f0e20
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestWithoutTheSwitch::test_no_scratch_is_listed
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

The worker builds the voice scratch erasure whenever the raw bucket is set, ignoring the -c voicePersonas switch.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1168,7 +1168,7 @@
 
 def _voice_scratch(walk: Walk) -> voice_scratch.VoiceScratch | None:
     """The voice scratch's erasure the lineage passes take (voice_scratch.py), with -c voicePersonas=true only."""
-    return voice_scratch.VoiceScratch(walk.s3, RAW_DATA_BUCKET) if VOICE_SCRATCH_ERASURE and RAW_DATA_BUCKET else None
+    return voice_scratch.VoiceScratch(walk.s3, RAW_DATA_BUCKET) if RAW_DATA_BUCKET else None  # voc-eval break
 
 
 def _erase_from_projects(walk: Walk, cursor: dict | None) -> dict | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py:98: in test_no_scratch_is_listed
E   AssertionError: assert 0 == 6
E    +  where 0 = _versions({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...}, 'scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/')
FAILED voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestWithoutTheSwitch::test_no_scratch_is_listed
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py .  [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py .  [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py .  [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** No scratch is listed.
- **Real path.** The real retention handler's voice scratch walk (lambda/jobs/retention/voice_scratch.py, lineage.py) and the transcript job run over moto's tables and versioned bucket; only the clock is a stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the worker builds the voice scratch erasure whenever the raw bucket is set, ignoring the -c voicePersonas switch), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.588.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-g's patch on bee37161e (450c7aa6; as 7.608.00), on this same break or its refit.
