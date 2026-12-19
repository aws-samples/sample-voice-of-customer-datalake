---
item: 7.133.00
test: voc-datalake/lambda/shared/test/test_platform_window_readers.py::test_an_absent_row_refuses_an_allow_source_of_the_deployment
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_platform_window_readers.py::test_an_absent_row_refuses_an_allow_source_of_the_deployment
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carried staged tree (1884a770, voc-mp-work), on Python 3.15.2. The author's tree was not edited.

## Break

`cached_source_profile_strict` no longer marks a profile's window unknown while the platform row is absent: an absent row reads as one that names no window for the source.

This replaces the first run's break (in shared/retention_defaults.py, a file this release adds), because a verdict's Break must be in a file that exists at its sha and the carry records at d8e375dab, before the release; this break is in the profiles' reader, which exists there, and undoes the same rule (absent is not empty).

```diff
diff --git a/voc-datalake/lambda/shared/source_profiles.py b/voc-datalake/lambda/shared/source_profiles.py
--- a/voc-datalake/lambda/shared/source_profiles.py
+++ b/voc-datalake/lambda/shared/source_profiles.py
@@ -511,7 +511,7 @@
     profile = profile_for(settings.profiles, source_id, default_pii=settings.default_pii, workspace=scope is not None)
     windows = cached_windows_or_none()
     merged = with_platform_window(profile, windows or {}, workspace=scope is not None)
-    return merged if windows is not None else {**merged, WINDOW_UNKNOWN: cached_state()}
+    return merged
 
 
 def source_profile_configured(source_id: str, scope: WorkspaceScope | None = None) -> bool:
```

## Red

```
_________ test_an_absent_row_refuses_an_allow_source_of_the_deployment _________
<scratch>/voc-datalake/lambda/shared/test/test_platform_window_readers.py:79: in test_an_absent_row_refuses_an_allow_source_of_the_deployment
    with pytest.raises(SourceProfilesUnavailable):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE SourceProfilesUnavailable
FAILED <scratch>/voc-datalake/lambda/shared/test/test_platform_window_readers.py::test_an_absent_row_refuses_an_allow_source_of_the_deployment
============================== 1 failed in 1.65s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_platform_window_readers.py::test_an_absent_row_refuses_an_allow_source_of_the_deployment
============================== 1 passed in 1.62s ===============================
```

```
============================== 1 passed in 1.60s ===============================
```

```
============================== 1 passed in 1.63s ===============================
```

## Reasons

- **Tests the item.** With no platform row, the ingestion reader's archive decision for a deployment source allowing personal data must refuse (`SourceProfilesUnavailable`), not pick a mode. The product's reader and `archive_mode` run over a moto table.
- **Real path.** The product's strict reader runs over a moto table holding the platform row and a profile that still carries an older window; nothing is mocked between them.
- **Not a tautology.** The expected values are literals of the test, not values the code under test computed.
- **Fails on the break.** With the profile answered as stored, the source keeps its profile's older window (line 63, `(400, 'Old copy') == (90, 'Contract clause 4')`).
- **Stable.** Green 3/3 after the restore (and its files, 21 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.133.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
