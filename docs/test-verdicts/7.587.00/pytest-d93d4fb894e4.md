---
item: 7.587.00
test: voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheRowsPrefix::test_a_forged_prefix_is_refused_and_the_job_deletes_nothing[ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/library/]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheRowsPrefix::test_a_forged_prefix_is_refused_and_the_job_deletes_nothing[ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/library/]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

prefix_of takes any named prefix again, as before the landing review's fix.

```diff
diff --git a/voc-datalake/lambda/shared/voice_sessions.py b/voc-datalake/lambda/shared/voice_sessions.py
--- a/voc-datalake/lambda/shared/voice_sessions.py
+++ b/voc-datalake/lambda/shared/voice_sessions.py
@@ -350,9 +350,7 @@
         return deployment
     ws = row.get(WORKSPACE_FIELD)
     own = scratch_prefix(sid, workspace=scope_from_message(row)) if isinstance(ws, str) and is_workspace_id(ws) else None
-    if named in (deployment, own):
-        return str(named)
-    raise ScratchPrefixRefused('A voice session row names a scratch prefix that is not its own')
+    return str(named)  # voc-eval break
 
 
 def evidence_key(prefix: str) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py F              [100%]
voc-datalake/lambda/shared/test/test_voice_transcripts.py:210: in test_a_forged_prefix_is_refused_and_the_job_deletes_nothing
E   Failed: DID NOT RAISE ScratchPrefixRefused
FAILED voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheRowsPrefix::test_a_forged_prefix_is_refused_and_the_job_deletes_nothing[ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/library/]
========================= 1 failed, 1 warning in 0.61s =========================
```

## Green

After `voice_sessions.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A forged prefix is refused and the job deletes nothing.
- **Real path.** The real voice routes, stores and jobs (lambda/shared/voice_sessions.py, voice_transcripts.py, ws_repo.py, the workspace export and delete jobs) run over moto's tables and versioned bucket; only the clock and the model are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (prefix_of takes any named prefix again, as before the landing review's fix), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.587.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-g's patches on ad7ff392c (d2aec24a, 3eaad675; as 7.607.00), on this same break or its refit.
