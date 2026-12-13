---
item: 7.585.00
test: voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_while_frozen_a_deployment_upload_is_extracted_as_before[freeze]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_while_frozen_a_deployment_upload_is_extracted_as_before[freeze]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

A standing freeze row is read as a move, so a deployment upload is refused during the freeze. In the scratch tree:

```diff
--- a/voc-datalake/lambda/product_doc_extractor/handler.py
+++ b/voc-datalake/lambda/product_doc_extractor/handler.py
@@ -1029,2 +1029,2 @@
-    if freeze.get('Item'):
-        return False
+    if freeze.get('Item'):
+        return True  # voc-eval2 break
```

## Red

```
_____ test_while_frozen_a_deployment_upload_is_extracted_as_before[freeze] _____
<scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py:125: in test_while_frozen_a_deployment_upload_is_extracted_as_before
    assert world.objects() == sorted([RAW_KEY, WS_RAW_KEY, EXTRACTED_KEY])
E   AssertionError: assert ['projects/pr...789abcdef.md'] == ['projects/pr...789abcdef.md']
E     
E     At index 0 diff: 'projects/proj_20261213101500_a1b2c3d4/product_docs/raw/0123456789abcdef.md' != 'projects/proj_20261213101500_a1b2c3d4/product_docs/extracted/0123456789abcdef.txt'
E     Right contains one more item: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/projects/proj_20261213101500_a1b2c3d4/product_docs/raw/0123456789abcdef.md'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_while_frozen_a_deployment_upload_is_extracted_as_before[freeze]
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_while_frozen_a_deployment_upload_is_extracted_as_before[freeze]
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (a standing freeze row is read as a move, so a deployment upload is refused during the freeze.).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert world.objects() == sorted([RAW_KEY, WS_RAW_KEY, EXTRACTED_KEY])` fails because nothing is extracted.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
