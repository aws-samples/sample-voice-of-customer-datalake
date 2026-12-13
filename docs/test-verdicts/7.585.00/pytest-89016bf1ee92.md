---
item: 7.585.00
test: voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_the_reads_are_shareds[neither]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_the_reads_are_shareds[neither]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

The stdlib mark read drifts from shared/migration_mark.py MARK_READ_ATTRIBUTES (lockstep broken). In the scratch tree:

```diff
--- a/voc-datalake/lambda/product_doc_extractor/handler.py
+++ b/voc-datalake/lambda/product_doc_extractor/handler.py
@@ -319,1 +319,1 @@
-MARK_READ_ATTRIBUTES = ('pk', 'sk', 'migrated_to')
+MARK_READ_ATTRIBUTES = ('pk', 'sk')  # voc-eval2 break
```

## Red

```
_____________________ test_the_reads_are_shareds[neither] ______________________
<scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py:221: in test_the_reads_are_shareds
    assert extractor.MARK_READ_ATTRIBUTES == migration_mark.MARK_READ_ATTRIBUTES
E   AssertionError: assert ('pk', 'sk') == ('pk', 'sk', 'migrated_to')
E     
E     Right contains one more item: 'migrated_to'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_the_reads_are_shareds[neither]
============================== 1 failed in 0.26s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_the_reads_are_shareds[neither]
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.24s ===============================
```

```
============================== 1 passed in 0.23s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (the stdlib mark read drifts from shared/migration_mark.py MARK_READ_ATTRIBUTES (lockstep broken).).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert extractor.MARK_READ_ATTRIBUTES == migration_mark.MARK_READ_ATTRIBUTES` fails.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
