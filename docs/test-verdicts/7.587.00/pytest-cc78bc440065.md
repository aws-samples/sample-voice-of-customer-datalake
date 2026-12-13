---
item: 7.587.00
test: voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheProductInterview::test_redacts_the_interviewers_echo_of_the_persons_words_too
digest: 1ec915f86979278a1a0f0b976f416d52405cc841bf5ae0a50e3d5c70b294ec89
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

The owner's "Fix it first" (08:51 UTC 12-13; voc-mp-h's S2 found the gap, tenet 6 and D8): a workspace's voice session kept its evidence and transcript parts under the deployment's scratch/voice/<ses…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheProductInterview::test_redacts_the_interviewers_echo_of_the_persons_words_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

_redacted ignores every_turn and redacts only the person's turns.

```diff
diff --git a/voc-datalake/lambda/shared/voice_transcripts.py b/voc-datalake/lambda/shared/voice_transcripts.py
--- a/voc-datalake/lambda/shared/voice_transcripts.py
+++ b/voc-datalake/lambda/shared/voice_transcripts.py
@@ -181,7 +181,7 @@
     ``every_turn`` (a product interview, 7.104.00 round 2) the interviewer's too: it confirms in a few words what it
     heard, so it repeats the person's words, an address or a number among them."""
     return [Turn(role=t.role, text=redact_text(t.text, language).text, interrupted=t.interrupted,
-                 feedback_ids=t.feedback_ids) if every_turn or t.role == 'user' else t for t in turns]
+                 feedback_ids=t.feedback_ids) if t.role == 'user' else t for t in turns]  # voc-eval break
 
 
 def _plain(text: str) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py F              [100%]
voc-datalake/lambda/shared/test/test_voice_transcripts.py:303: in test_redacts_the_interviewers_echo_of_the_persons_words_too
E   assert (False, False) == (True, True)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheProductInterview::test_redacts_the_interviewers_echo_of_the_persons_words_too
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `voice_transcripts.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Redacts the interviewers echo of the persons words too.
- **Real path.** The real voice routes, stores and jobs (lambda/shared/voice_sessions.py, voice_transcripts.py, ws_repo.py, the workspace export and delete jobs) run over moto's tables and versioned bucket; only the clock and the model are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (_redacted ignores every_turn and redacts only the person's turns), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.587.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-g's patches on ad7ff392c (d2aec24a, 3eaad675; as 7.607.00), on this same break or its refit.
