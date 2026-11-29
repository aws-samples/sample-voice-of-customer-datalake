---
item: 7.106.00
test: voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_twin_reads_only_the_workspace_its_event_names
digest: 28abe39af28c5bbddbd3c758a305520f931c744794b89c2929ebd7a5b3a7d99e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead-3h/s3b
sha: 431b352de
tree: 449212805cd82954d39ea16c43ef780d9d677533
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

A re-evaluation: the test's file changed in 7.137.00 (one assertion of another test names the counter key `#LAST`),
which moved this test's digest. The command was run on a scratch tree at 74efdaecb plus 7.137.00's staged lambda
files, each checked byte-equal with `cmp`. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`).
Interpreter: CPython 3.15.2.

## Break

The twin's claim drops the workspace its event names, in the scratch tree:

```diff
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
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
collected 1 item
____________ test_the_twin_reads_only_the_workspace_its_event_names ____________
<scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py:479: in test_the_twin_reads_only_the_workspace_its_event_names
E   AssertionError: assert {'status': 'skipped'} == {'status': 'done'}
E     
E     Differing items:
E     {'status': 'skipped'} != {'status': 'done'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_twin_reads_only_the_workspace_its_event_names
```

## Green

Restored from a byte copy (no diff against the tree's HEAD for that file), then three runs:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_twin_reads_only_the_workspace_its_event_names
============================== 1 passed in 0.77s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_twin_reads_only_the_workspace_its_event_names
============================== 1 passed in 0.78s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_twin_reads_only_the_workspace_its_event_names
============================== 1 passed in 0.77s ===============================
```

## Reasons

- **tests_item**: the twin, run on its workspace's event, answers `done` and reads that workspace's rows only, which
  is the item's per-workspace read.
- **real_path**: the real worker runs over the test world's moto tables; the store is the only fake, at the AWS edge.
- **fails_on_break**: with the claim's scope dropped, the twin skips the workspace's document (`skipped`, not
  `done`). That is red at its own assertion.
- **not_tautology**: the expected outcomes are the test's literals.
- **stable_3x**: three green runs, 1 passed each, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
