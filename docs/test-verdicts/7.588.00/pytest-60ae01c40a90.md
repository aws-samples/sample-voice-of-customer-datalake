---
item: 7.588.00
test: voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestTheParts::test_session_of[scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/evidence.json-0f8fad5b-d9cb-469f-a165-70867728950e]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestTheParts::test_session_of[scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/evidence.json-0f8fad5b-d9cb-469f-a165-70867728950e]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

The session id pattern expects upper-case hex while uuid4 ids are lower case, so no evidence is recognised (kills the evidence.json case).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/voice_scratch.py b/voc-datalake/lambda/jobs/retention/voice_scratch.py
--- a/voc-datalake/lambda/jobs/retention/voice_scratch.py
+++ b/voc-datalake/lambda/jobs/retention/voice_scratch.py
@@ -63,7 +63,7 @@
 CURSOR_KEYS: Final = (AFTER, PAGES, DONE)
 
 #: A session id (shared/voice_sessions.py: ``uuid.uuid4()``), the one segment between the place and ``evidence.json``.
-_SESSION: Final = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')
+_SESSION: Final = re.compile(r'[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}')  # voc-eval break
 _EVIDENCE: Final = 'evidence.json'
 
 
```

## Red

```
_ TestTheParts.test_session_of[scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/evidence.json-0f8fad5b-d9cb-469f-a165-70867728950e] _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py:179: in test_session_of
    assert voice_scratch.session_of(key, 'scratch/voice/') == session
E   AssertionError: assert None == '0f8fad5b-d9cb-469f-a165-70867728950e'
E    +  where None = <function session_of at 0xe437fcbd22a0>('scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/evidence.json', 'scratch/voice/')
E    +    where <function session_of at 0xe437fcbd22a0> = voice_scratch.session_of
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestTheParts::test_session_of[scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/evidence.json-0f8fad5b-d9cb-469f-a165-70867728950e]
============================== 1 failed in 0.13s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_voice_scratch_erasure.py::TestTheParts::test_session_of[scratch/voice/0f8fad5b-d9cb-469f-a165-70867728950e/evidence.json-0f8fad5b-d9cb-469f-a165-70867728950e]
============================== 1 passed in 0.10s ===============================
```

```
============================== 1 passed in 0.10s ===============================
```

```
============================== 1 passed in 0.10s ===============================
```

## Reasons

- **Tests the item.** Session of.
- **Real path.** The real retention handler's voice scratch walk (lambda/jobs/retention/voice_scratch.py, lineage.py) and the transcript job run over moto's tables and versioned bucket; only the clock is a stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the session id pattern expects upper-case hex while uuid4 ids are lower case, so no evidence is recognised (kills the evidence.json case)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.588.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-g's patch on bee37161e (450c7aa6; as 7.608.00), on this same break or its refit.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
