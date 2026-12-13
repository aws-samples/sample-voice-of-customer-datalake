---
item: 7.588.00
test: voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestTheDeploymentsScratch::test_a_session_citing_an_erased_review_goes_whole_every_version_and_the_others_stay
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestTheDeploymentsScratch::test_a_session_citing_an_erased_review_goes_whole_every_version_and_the_others_stay
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

voice_sessions_erased adds the number of reviews the session cited instead of one per session deleted.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/voice_scratch.py b/voc-datalake/lambda/jobs/retention/voice_scratch.py
--- a/voc-datalake/lambda/jobs/retention/voice_scratch.py
+++ b/voc-datalake/lambda/jobs/retention/voice_scratch.py
@@ -145,7 +145,7 @@
         for session, ids in sessions:
             if hits.intersection(ids):
                 self._delete(f'{prefix}{session}/')
-                run[VOICE_SCRATCH_COUNTER] = int(run.get(VOICE_SCRATCH_COUNTER) or 0) + 1
+                run[VOICE_SCRATCH_COUNTER] = int(run.get(VOICE_SCRATCH_COUNTER) or 0) + len(ids)  # voc-eval break
         if page.get('IsTruncated') and keys:
             return {**at, AFTER: keys[-1], PAGES: pages + 1}
         return {**{name: value for name, value in at.items() if name not in CURSOR_KEYS}, DONE: True}
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py:79: in test_a_session_citing_an_erased_review_goes_whole_every_version_and_the_others_stay
E   AssertionError: assert (Decimal('2'), Decimal('2')) == (1, 1)
E     
E     At index 0 diff: Decimal('2') != 1
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestTheDeploymentsScratch::test_a_session_citing_an_erased_review_goes_whole_every_version_and_the_others_stay
========================= 1 failed, 1 warning in 0.58s =========================
```

## Green

After `voice_scratch.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py .  [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py .  [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py .  [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A session citing an erased review goes whole every version and the others stay.
- **Real path.** The real retention handler's voice scratch walk (lambda/jobs/retention/voice_scratch.py, lineage.py) and the transcript job run over moto's tables and versioned bucket; only the clock is a stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (voice_sessions_erased adds the number of reviews the session cited instead of one per session deleted), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.588.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-g's patch on bee37161e (450c7aa6; as 7.608.00), on this same break or its refit.
