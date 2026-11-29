---
item: 7.122.00
test: voc-datalake/lambda/shared/test/test_source_default_pii.py::TestTheIngestionReader::test_a_new_deployment_redacts_a_source_nobody_profiled
digest: ea48052d9217a576a3287d9b382142703c01f57eb848ef107d0b165aa39ade4c
verdict: ACCEPT
evaluator: voc-eval/15
author: voc-p7110-00/author
sha: 431b352de3543adf6f686635474acc4d7c92981e
tree: d71d245a03aedcdb1a63d03a0380eed2168826ec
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
@@ -307,7 +307,7 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_source_default_pii.py F
voc-datalake/lambda/shared/test/test_source_default_pii.py:125: in test_a_new_deployment_redacts_a_source_nobody_profiled
E   AssertionError: assert 'allow' == 'redact'
FAILED voc-datalake/lambda/shared/test/test_source_default_pii.py::TestTheIngestionReader::test_a_new_deployment_redacts_a_source_nobody_profiled
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `source_profiles.py` was copied back and compared byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_default_pii.py .
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_default_pii.py .
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_default_pii.py .
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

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
