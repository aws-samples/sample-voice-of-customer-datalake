---
item: 7.585.00
test: voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_a_projects_object_that_is_not_an_upload_reads_neither[own-text]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_a_projects_object_that_is_not_an_upload_reads_neither[own-text]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Any projects/ object, the extractor's own text included, counts as a deployment upload and triggers the move reads. In the scratch tree:

```diff
--- a/voc-datalake/lambda/product_doc_extractor/handler.py
+++ b/voc-datalake/lambda/product_doc_extractor/handler.py
@@ -1186,1 +1186,1 @@
-        return RAW_KEY_PATTERN.fullmatch(_record_key(record)) is not None
+        return _record_key(record).startswith('projects/')  # voc-eval2 break
```

## Red

```
_____ test_a_projects_object_that_is_not_an_upload_reads_neither[own-text] _____
<scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py:206: in test_a_projects_object_that_is_not_an_upload_reads_neither
    assert workspaces.mock_calls == []
E   AssertionError: assert [call.get_ite...().__bool__()] == []
E     
E     Left contains 3 more items, first extra item: call.get_item(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, ConsistentRead=True, ProjectionExpression='pk, sk')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_a_projects_object_that_is_not_an_upload_reads_neither[own-text]
============================== 1 failed in 0.26s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_a_projects_object_that_is_not_an_upload_reads_neither[own-text]
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.24s ===============================
```

```
============================== 1 passed in 0.23s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (any projects/ object, the extractor's own text included, counts as a deployment upload and triggers the move reads.).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert workspaces.mock_calls == []` fails because the freeze get_item is called on the MagicMock table.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
