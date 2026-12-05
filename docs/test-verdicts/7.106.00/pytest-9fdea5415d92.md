---
item: 7.106.00
test: voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_twin_reads_only_the_workspace_its_event_names
digest: 55e32a14ebe7803fa92cddcbb0c77b0456f18d109a00f1e9141470960158ea40
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-lead-3h/s3b
sha: 1af767042
tree: 447d95b6ca3acc2046d0ba792c4a023ad7938c7a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's product-context extractors work per workspace: the source twin, which reads a document's text for the
extract, reads only the workspace its event names, never another workspace's or the deployment's rows.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_twin_reads_only_the_workspace_its_event_names
```

A re-evaluation: the test's file changed in 7.194.00 (3h-S8 threads the extract, so two tests that pinned its refusal
in a workspace are gone and one assertion now names `JOB_ROUTES`), which moved this test's digest. The command was run
on a scratch tree at 5d114b8f9 whose `voc-datalake/lambda` was made equal to 7.194.00's carried staged tree (`diff -rq`
empty, caches aside). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython
3.15.2.

## Break

The twin's claim drops the workspace its event names.

```diff
diff --git a/voc-datalake/lambda/shared/product_source_worker.py b/voc-datalake/lambda/shared/product_source_worker.py
--- a/voc-datalake/lambda/shared/product_source_worker.py
+++ b/voc-datalake/lambda/shared/product_source_worker.py
@@ -191,7 +191,7 @@
     if refused or len(texts) != len(ids):
         logger.error('Product source extraction event refused')
         return None
-    return _Claim(texts[0], texts[1], texts[2], scope)
+    return _Claim(texts[0], texts[1], texts[2], None)
 
 
 def _read_claimed(table: Any, claim: _Claim) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_product_routes_workspace.py F          [100%]
voc-datalake/lambda/api/test/test_product_routes_workspace.py:469: in test_the_twin_reads_only_the_workspace_its_event_names
E   AssertionError: assert {'status': 'skipped'} == {'status': 'done'}
E     
E     Differing items:
E     {'status': 'skipped'} != {'status': 'done'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_twin_reads_only_the_workspace_its_event_names
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `product_source_worker.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_product_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the twin, run on its workspace's event, answers `done` and reads that workspace's rows only, which
  is the item's per-workspace read.
- **real_path**: the real worker runs over the test world's moto tables; the store is the only fake, at the AWS edge.
- **fails_on_break**: with the claim's scope dropped, the twin skips the workspace's document (`skipped`, not
  `done`). That is red at its own assertion.
- **not_tautology**: the expected outcomes are the test's literals.
- **stable_3x**: three green runs, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
