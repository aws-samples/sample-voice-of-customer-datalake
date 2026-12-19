---
item: 7.133.00
test: voc-datalake/lambda/shared/test/test_platform_window_readers.py::test_the_deployments_source_takes_the_platform_window_not_its_profiles
digest: eaa3e58a6299e7082e8311f527b45b2312566eea24f4d95b823af7c764c72a9b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-m0c/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
@@ -510,7 +510,7 @@
         raise SourceProfilesUnavailable
     profile = profile_for(settings.profiles, source_id, default_pii=settings.default_pii, workspace=scope is not None)
     windows = cached_windows_or_none()
-    merged = with_platform_window(profile, windows or {}, workspace=scope is not None)
+    merged = profile
     return merged if windows is not None else {**merged, WINDOW_UNKNOWN: cached_state()}
 
 
```

## Red

```
____ test_the_deployments_source_takes_the_platform_window_not_its_profiles ____
<scratch>/voc-datalake/lambda/shared/test/test_platform_window_readers.py:63: in test_the_deployments_source_takes_the_platform_window_not_its_profiles
    assert _window(cached_source_profile_strict('webscraper')) == (90, 'Contract clause 4')
E   AssertionError: assert (400, 'Old copy') == (90, 'Contract clause 4')
E     
E     At index 0 diff: 400 != 90
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_platform_window_readers.py::test_the_deployments_source_takes_the_platform_window_not_its_profiles
============================== 1 failed in 1.65s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_platform_window_readers.py::test_the_deployments_source_takes_the_platform_window_not_its_profiles
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

```
============================== 1 passed in 1.66s ===============================
```

## Reasons

- **Tests the item.** A deployment source's window and basis must be the platform row's (90 days, 'Contract clause 4'), never the older copy its profile still holds. The product's reader runs over a moto table.
- **Real path.** The product's strict reader (`cached_source_profile_strict`) and `archive_mode` run over a moto table holding the deployment's sources row and no platform row; nothing is mocked between them.
- **Not a tautology.** The expected values are literals of the test, not values the code under test computed.
- **Fails on the break.** With an absent row read as one naming no window, `archive_mode` picks a mode instead of refusing (line 79, `DID NOT RAISE SourceProfilesUnavailable`).
- **Stable.** Green 3/3 after the restore (and its files, 21 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.133.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
