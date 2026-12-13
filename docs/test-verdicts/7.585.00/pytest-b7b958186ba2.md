---
item: 7.585.00
test: voc-datalake/lambda/product_doc_extractor/test/test_workspace_uploads.py::test_the_deployments_upload_sends_the_requests_it_sent_before
digest: 1c8f7e634c5ebe7dc265a9ee102cc22471307ea1d8fccf4bea0249d2d93a9cae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/product_doc_extractor/test/test_workspace_uploads.py::test_the_deployments_upload_sends_the_requests_it_sent_before
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Puts back the release's change: a deployment upload no longer reads the freeze row and the mark before its record. In the scratch tree:

```diff
--- a/voc-datalake/lambda/product_doc_extractor/handler.py
+++ b/voc-datalake/lambda/product_doc_extractor/handler.py
@@ -1405,1 +1405,1 @@
-    moved = uploads and _deployment_moved()
+    moved = False  # voc-eval2 break
```

## Red

```
________ test_the_deployments_upload_sends_the_requests_it_sent_before _________
<scratch>/voc-datalake/lambda/product_doc_extractor/test/test_workspace_uploads.py:340: in test_the_deployments_upload_sends_the_requests_it_sent_before
    assert recorded == [
E   AssertionError: assert [('projects',..., ...}, ...})] == [('workspaces...utf-8'}), ...]
E     
E     At index 0 diff: ('projects', 'get_item', {'Key': {'pk': 'PROJECT#proj_1', 'sk': 'PRODUCT_DOC#abc123'}}) != ('workspaces', 'get_item', {'Key': {'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, 'ConsistentRead': True, 'ProjectionExpression': 'pk, sk'})
E     Right contains 2 more items, first extra item: ('s3', 'put_object', {'Bucket': 'test-raw-data-bucket', 'Key': 'projects/proj_1/product_docs/extracted/abc123.txt', 'Body': b'notes', 'ContentType': 'text/plain; charset=utf-8'})
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/product_doc_extractor/test/test_workspace_uploads.py::test_the_deployments_upload_sends_the_requests_it_sent_before
============================== 1 failed in 0.26s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/product_doc_extractor/test/test_workspace_uploads.py::test_the_deployments_upload_sends_the_requests_it_sent_before
============================== 1 passed in 0.24s ===============================
```

```
============================== 1 passed in 0.23s ===============================
```

```
============================== 1 passed in 0.23s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (puts back the release's change: a deployment upload no longer reads the freeze row and the mark before its record.).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The pinned `assert recorded == [...]` fails because the two voc-workspaces get_item requests are missing at the start.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
