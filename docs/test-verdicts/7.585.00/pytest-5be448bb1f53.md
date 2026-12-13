---
item: 7.585.00
test: voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_once_moved_a_workspaces_upload_still_goes
digest: 5c10c7b68fd3387cc3de3f95321e961ac1e48cabfd517c6fca8854b850c3c8b0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The route split's slice C2 (docs/multi-workspace.md, the cut-over's precondition (e4), question 10): after the close, an S3 object outside ws/ is refused and kept.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_once_moved_a_workspaces_upload_still_goes
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Once moved, a workspace's upload is dropped too, when only deployment uploads should be refused. In the scratch tree:

```diff
--- a/voc-datalake/lambda/product_doc_extractor/handler.py
+++ b/voc-datalake/lambda/product_doc_extractor/handler.py
@@ -1205,3 +1205,4 @@
-    if key.startswith(WORKSPACE_OBJECT_PREFIX):
-        _process_workspace_upload(key, bucket, obj)
-        return
+    if key.startswith(WORKSPACE_OBJECT_PREFIX):
+        if not _deployment_moved():  # voc-eval2 break
+            _process_workspace_upload(key, bucket, obj)
+        return
```

## Red

```
________________ test_once_moved_a_workspaces_upload_still_goes ________________
<scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py:112: in test_once_moved_a_workspaces_upload_still_goes
    assert moved.objects() == sorted([RAW_KEY, WS_RAW_KEY, WS_EXTRACTED_KEY])
E   AssertionError: assert ['projects/pr...789abcdef.md'] == ['projects/pr...789abcdef.md']
E     
E     At index 1 diff: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/projects/proj_20261213101500_a1b2c3d4/product_docs/raw/0123456789abcdef.md' != 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/projects/proj_20261213101500_a1b2c3d4/product_docs/extracted/0123456789abcdef.txt'
E     Right contains one more item: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/projects/proj_20261213101500_a1b2c3d4/product_docs/raw/0123456789abcdef.md'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_once_moved_a_workspaces_upload_still_goes
============================== 1 failed in 0.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_once_moved_a_workspaces_upload_still_goes
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (once moved, a workspace's upload is dropped too, when only deployment uploads should be refused.).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert moved.objects() == sorted([RAW_KEY, WS_RAW_KEY, WS_EXTRACTED_KEY])` fails because no workspace text is written.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
