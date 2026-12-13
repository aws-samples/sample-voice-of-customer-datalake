---
item: 7.587.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py::test_the_delete_removes_its_sessions_scratch_every_version_and_no_other
digest: aff3484d0c0df134ba202398be204634d0f397f9759f16df4a6dd59b5df6d4e5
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py::test_the_delete_removes_its_sessions_scratch_every_version_and_no_other
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

The hard delete's version listing leaves ws/{ws}/scratch/ out (the export's left-out rule copied into the delete layer), so the scratch's versions outlive the delete.

```diff
diff --git a/voc-datalake/lambda/shared/ws_repo.py b/voc-datalake/lambda/shared/ws_repo.py
--- a/voc-datalake/lambda/shared/ws_repo.py
+++ b/voc-datalake/lambda/shared/ws_repo.py
@@ -1576,7 +1576,8 @@
             request.update(KeyMarker=self._checked(key_marker), VersionIdMarker=version_marker)
         response = self._s3.list_object_versions(**request)
         versions = [ObjectVersion(self._checked(entry.get('Key')), str(entry.get('VersionId') or 'null'))
-                    for part in ('Versions', 'DeleteMarkers') for entry in response.get(part) or []]
+                    for part in ('Versions', 'DeleteMarkers') for entry in response.get(part) or []
+                    if not str(entry.get('Key')).startswith(f'{s3_prefix(self.scope)}{SCRATCH_FOLDER}/')]  # voc-eval break
         following_page = ((str(response['NextKeyMarker']), str(response.get('NextVersionIdMarker') or ''))
                           if response.get('IsTruncated') else None)
         return VersionPage(versions, following_page)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py F  [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py:149: in test_the_delete_removes_its_sessions_scratch_every_version_and_no_other
E   assert [2, 2, 2, 2, 2, 2, ...] == [0, 0, 0, 0, 0, 0, ...]
E     
E     At index 0 diff: 2 != 0
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py::test_the_delete_removes_its_sessions_scratch_every_version_and_no_other
========================= 1 failed, 1 warning in 2.60s =========================
```

## Green

After `ws_repo.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py .  [100%]
========================= 1 passed, 1 warning in 2.60s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py .  [100%]
========================= 1 passed, 1 warning in 2.57s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_voice_sessions.py .  [100%]
========================= 1 passed, 1 warning in 2.57s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The delete removes its sessions scratch every version and no other.
- **Real path.** The real voice routes, stores and jobs (lambda/shared/voice_sessions.py, voice_transcripts.py, ws_repo.py, the workspace export and delete jobs) run over moto's tables and versioned bucket; only the clock and the model are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the hard delete's version listing leaves ws/{ws}/scratch/ out (the export's left-out rule copied into the delete layer), so the scratch's versions outlive the delete), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.587.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-g's patches on ad7ff392c (d2aec24a, 3eaad675; as 7.607.00), on this same break or its refit.
