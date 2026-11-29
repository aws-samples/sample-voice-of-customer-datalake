---
item: 7.133.00
test: voc-datalake/lambda/shared/test/test_platform_window_readers.py::test_the_deployments_source_takes_the_platform_window_not_its_profiles
digest: d39e03aa6bcdd0349f095269957697eb8f918df86f1be7ba4c093a4fb04b5957
verdict: ACCEPT
evaluator: voc-eval/32
author: voc-m0c/author
sha: d8e375dab
tree: 1884a77011541ad6a04b6b33010d5d6cbd048947
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The retention windows' platform home (3h-M0c): every source's retention window and its legal basis live in one platform row, read by every ingestion path and by the retention run, never from a profile. Until the upgrade step has moved them (the row absent or unfinished), the retention run fails by name without deleting anything, and an ingestion path that must choose how to archive a source allowing personal data refuses (the 503 its caller retries) rather than guess.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_platform_window_readers.py::test_the_deployments_source_takes_the_platform_window_not_its_profiles
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carried staged tree (1884a770, voc-mp-work), on Python 3.15.2. The author's tree was not edited.

## Break

`cached_source_profile_strict` answers the profile as stored, with no platform window merged in, so a source keeps the older window its profile still holds.

This replaces the first run's break (the merge order swapped in shared/retention_defaults.py, a file this release adds), because a verdict's Break must be in a file that exists at its sha and the carry records at d8e375dab, before the release; this break is in the profiles' reader, which exists there.

```diff
diff --git a/voc-datalake/lambda/shared/source_profiles.py b/voc-datalake/lambda/shared/source_profiles.py
--- a/voc-datalake/lambda/shared/source_profiles.py
+++ b/voc-datalake/lambda/shared/source_profiles.py
@@ -468,7 +468,7 @@
         raise SourceProfilesUnavailable
     profile = profile_for(settings.profiles, source_id, default_pii=settings.default_pii, workspace=scope is not None)
     windows = cached_windows_or_none()
-    merged = with_platform_window(profile, windows or {}, workspace=scope is not None)
+    merged = profile
     return merged if windows is not None else {**merged, WINDOW_UNKNOWN: cached_state()}
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_window_readers.py F        [100%]
voc-datalake/lambda/shared/test/test_platform_window_readers.py:63: in test_the_deployments_source_takes_the_platform_window_not_its_profiles
E   AssertionError: assert (400, 'Old copy') == (90, 'Contract clause 4')
E     
E     At index 0 diff: 400 != 90
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_platform_window_readers.py::test_the_deployments_source_takes_the_platform_window_not_its_profiles
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `source_profiles.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_window_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_window_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_platform_window_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A deployment source's window and basis must be the platform row's (90 days, 'Contract clause 4'), never the older copy its profile still holds. The product's reader runs over a moto table.
- **Real path.** The product's strict reader (`cached_source_profile_strict`) and `archive_mode` run over a moto table holding the deployment's sources row and no platform row; nothing is mocked between them.
- **Not a tautology.** The expected values are literals of the test, not values the code under test computed.
- **Fails on the break.** With an absent row read as one naming no window, `archive_mode` picks a mode instead of refusing (line 79, `DID NOT RAISE SourceProfilesUnavailable`).
- **Stable.** Green 3/3 after the restore (and its files, 21 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/32 on the carried tree (1884a770, recorded at d8e375dab): the Break, Red and Green above are that run's, with the break moved to a file that exists at the recording sha (see Break). The Item, Command and Reasons are the earlier verdict's, which still hold.
