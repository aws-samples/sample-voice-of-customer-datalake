---
item: 7.122.00
test: voc-datalake/lambda/shared/test/test_source_default_pii.py::TestTheIngestionReader::test_a_new_deployment_redacts_a_source_nobody_profiled
digest: f88951291cf1edada1375d0bd916275ae4aa77384613e85e50b59814e6949034
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-p7110-00/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Privacy by default: a source nobody profiled gets the scope's stored default PII policy, and a new deployment's is seeded with `redact` at deploy time (an older deployment keeps `allow` until an admin switches it). An admin's change of the default is saved with one audit row naming who changed it, from what, to what.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_source_default_pii.py::TestTheIngestionReader::test_a_new_deployment_redacts_a_source_nobody_profiled
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree d71d245a on 431b352de, `git show :PATH`), on Python 3.15.2. The author's tree was not edited.

## Break

A profiles row's stored `default_pii` is ignored (read as never saved), as before this release.

```diff
diff --git a/voc-datalake/lambda/shared/source_profiles.py b/voc-datalake/lambda/shared/source_profiles.py
--- a/voc-datalake/lambda/shared/source_profiles.py
+++ b/voc-datalake/lambda/shared/source_profiles.py
@@ -364,7 +364,7 @@
 def stored_default_pii(item: Mapping[str, Any]) -> str | None:
     """A profiles row's ``default_pii``: None when absent (never saved), ValueError when outside ``PII_POLICIES``
     (a corrupt row, never read as ``allow``)."""
-    raw = item.get('default_pii')
+    raw = None
     if raw is None:
         return None
     if not isinstance(raw, str) or raw not in PII_POLICIES:
```

## Red

```
E   AssertionError: assert 'allow' == 'redact'
E     
E     - redact
E     + allow
FAILED <scratch>/voc-datalake/lambda/shared/test/test_source_default_pii.py::TestTheIngestionReader::test_a_new_deployment_redacts_a_source_nobody_profiled
============================== 1 failed in 0.50s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_source_default_pii.py::TestTheIngestionReader::test_a_new_deployment_redacts_a_source_nobody_profiled
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **Tests the item.** With a new deployment's row (`default_pii: redact`, no profiles), the ingestion's own reader
  must give an unprofiled source `redact`. Its sibling tests (not registered) pin the older deployment's `allow`, a
  workspace's own default and a corrupt default failing closed.
- **Real path.** `shared/source_profiles.py` `cached_source_profile_strict` runs over a stored row (the store faked at
  its edge by the file's `_stored`).
- **Fails on the break.** With the stored default ignored the source gets `allow`: line 125.
- **Not a tautology.** The expected values are literals in the test, not values the code under test computed.
- **Stable.** Green 3/3 after the restore (and the three files, 94 passed, before the breaks); no clock or sleep in the
  asserted values.
- **Runs in the gate.** `brief` resolved the node; its file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.122.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
