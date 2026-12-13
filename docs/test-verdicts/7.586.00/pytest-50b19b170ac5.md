---
item: 7.586.00
test: voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_each_record_is_told_the_move_by_its_caller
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

The route split's slice C3 (docs/multi-workspace.md, the cut-over's precondition (e4), question 9): after the close, email to the deployment's aliases is default's.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_each_record_is_told_the_move_by_its_caller
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

`moved` gets a default again, so a caller can leave it out. In the scratch tree:

```diff
--- a/voc-datalake/lambda/product_doc_extractor/handler.py
+++ b/voc-datalake/lambda/product_doc_extractor/handler.py
@@ -1191,1 +1191,1 @@
-def _process_record(record: dict, *, moved: bool) -> None:
+def _process_record(record: dict, *, moved: bool = False) -> None:  # voc-eval2 break
```

## Red

```
_______________ test_each_record_is_told_the_move_by_its_caller ________________
<scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py:267: in test_each_record_is_told_the_move_by_its_caller
    assert (moved.kind, moved.default) == (inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.empty)
E   AssertionError: assert (<_ParameterK...LY: 3>, False) == (<_ParameterK...pect._empty'>)
E     
E     At index 1 diff: False != <class 'inspect._empty'>
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_each_record_is_told_the_move_by_its_caller
============================== 1 failed in 0.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/product_doc_extractor/test/test_deployment_moved.py::test_each_record_is_told_the_move_by_its_caller
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (`moved` gets a default again, so a caller can leave it out.).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert (moved.kind, moved.default) == (KEYWORD_ONLY, Parameter.empty)` fails because the default is False.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
