---
item: 7.587.00
test: voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheProductInterview::test_deletes_its_scratch_files_and_runs_once
digest: 194b170f43f0e5f99b786705da4d9a0af94055d1f32fb896c3739b45e8d8bcfb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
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

The owner's "Fix it first" (08:51 UTC 12-13; voc-mp-h's S2 found the gap, tenet 6 and D8): a workspace's voice session kept its evidence and transcript parts under the deployment's scratch/voice/<ses…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheProductInterview::test_deletes_its_scratch_files_and_runs_once
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

Finalize deletes only the transcript parts, leaving the evidence.

```diff
diff --git a/voc-datalake/lambda/shared/voice_transcripts.py b/voc-datalake/lambda/shared/voice_transcripts.py
--- a/voc-datalake/lambda/shared/voice_transcripts.py
+++ b/voc-datalake/lambda/shared/voice_transcripts.py
@@ -286,7 +286,7 @@
         logger.warning('A voice session row names a scratch prefix that is not its own; nothing deleted',
                        extra={'session_id': sid})
         prefix = None
-    refused = delete_every_version(stores.s3, stores.bucket, prefix) if prefix is not None else 0
+    refused = delete_every_version(stores.s3, stores.bucket, prefix + 'transcript/') if prefix is not None else 0  # voc-eval break
     if refused:
         logger.warning('Some voice session files could not be deleted; scratch/ expires them', extra={
             'session_id': sid, 'refused': refused})
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py F              [100%]
voc-datalake/lambda/shared/test/test_voice_transcripts.py:323: in test_deletes_its_scratch_files_and_runs_once
E   assert ([{'ETag': '"...n', ...}], []) == ([], [])
E     
E     At index 0 diff: [{'ETag': '"3fbed8ad9f33c1fd7b4f64ee5d8e18a4"', 'Size': 83, 'StorageClass': 'STANDARD', 'Key': 'scratch/voice/00000000-0000-4000-8000-000000000002/evidence.json', 'VersionId': '4ec0e9ae-9adc-459a-bd8b-0964637e0407', 'IsLatest': True, 'LastModified': datetime.datetime(2026, 12, 21, 12, 0, tzinfo=tzlocal()), 'Owner': {'DisplayName': 'webfile', 'ID': '75aa57f09aa0c8caeab4f8c24e
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_voice_transcripts.py::TestTheProductInterview::test_deletes_its_scratch_files_and_runs_once
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `voice_transcripts.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_voice_transcripts.py .              [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

## Reasons

- **Tests the item.** Deletes its scratch files and runs once.
- **Real path.** The real voice routes, stores and jobs (lambda/shared/voice_sessions.py, voice_transcripts.py, ws_repo.py, the workspace export and delete jobs) run over moto's tables and versioned bucket; only the clock and the model are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (finalize deletes only the transcript parts, leaving the evidence), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.587.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-g's patches on ad7ff392c (d2aec24a, 3eaad675; as 7.607.00), on this same break or its refit.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
