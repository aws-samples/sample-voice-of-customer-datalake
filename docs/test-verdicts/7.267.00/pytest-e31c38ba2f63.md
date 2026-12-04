---
item: 7.267.00
test: voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
digest: c06b2664998350f591bd6d3631431b809b200fedbd1d1a2511ba18a6688b2d22
verdict: ACCEPT
evaluator: voc-eval/180
author: voc-mp-c/author
sha: 13c9b42a2
tree: fdadbe2aac63adafedc3db827dd9686863d253fe
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Radar's stores, its scan job (the handler and a brand's scan) and the category gate's configuration reads join the keyword guard (3h S1c-c, the guard part): each takes `workspace` keyword-only with no default, every caller names its scope (the deployment's `workspace=None`, the default it took before), and the ratchet of literal Nones counts each one. No behaviour changes.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 13c9b42a2, the carry's base.

## Break

The Radar review route's `stored_review` call names no `workspace`.

```diff
diff --git a/voc-datalake/lambda/api/radar_handler.py b/voc-datalake/lambda/api/radar_handler.py
--- a/voc-datalake/lambda/api/radar_handler.py
+++ b/voc-datalake/lambda/api/radar_handler.py
@@ -389,7 +389,7 @@
     """One review of the brand, with its enrichment (the review modal); 404 when absent or out of scope."""
     scope = _scope()
     brand = _brand(scope, brand_key)
-    item = stored_review(get_radar_table(), brand.key, feedback_id, workspace=_workspace())
+    item = stored_review(get_radar_table(), brand.key, feedback_id)
     if item is None or not category_access.admits_item(scope, item):
         raise NotFoundError('Radar review not found')
     return {'brand': {'key': brand.key, 'label': brand.label}, 'review': review_detail_view(item)}
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py F      [100%]
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py:726: in test_every_call_passes_its_workspace
E   AssertionError: a project store is called without its scope: pass `workspace=` (None for the deployment, the resolved scope in a workspace): 1 calls
E     lambda/api/radar_handler.py:392: shared.radar_reviews.stored_review is called without workspace=
E   assert not ['lambda/api/radar_handler.py:392: shared.radar_reviews.stored_review is called without workspace=']
FAILED voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
========================= 1 failed, 1 warning in 7.54s =========================
```

## Green

After `radar_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 7.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 7.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 7.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every call into a guarded store names its `workspace`.
- **Real path.** The guard's real scan of the repository's own source (its AST over GUARDED's modules and their callers).
- **Not a tautology.** The expected answer is the scan's over the real code; the ratchet's counts are the test's literals.
- **Fails on the break.** With the break (the Radar review route's `stored_review` call names no `workspace`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/180 on voc-lead's carry of voc-mp-c's 935a93f0e as 7.267.00 (tree fdadbe2a, at 13c9b42a2), the first record of this test: the Break, Red and Green above are this run's.
