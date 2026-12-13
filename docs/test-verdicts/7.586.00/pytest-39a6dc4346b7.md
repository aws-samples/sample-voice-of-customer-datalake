---
item: 7.586.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_the_refusal_names_at_most_fifty_objects_and_counts_the_rest[cap]
digest: fa77d18aa62e2e46f6e8fc5061cbbdc492cbfb4629ec1b56ff731d78ec28a9e3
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_the_refusal_names_at_most_fifty_objects_and_counts_the_rest[cap]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Exactly 50 keys get an objects_not_named count of 0, though none were left out. In the scratch tree:

```diff
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -344,1 +344,1 @@
-    if len(keys) > _REFUSED_OBJECTS_CAP:
+    if len(keys) >= _REFUSED_OBJECTS_CAP:  # voc-eval2 break
```

## Red

```
____ test_the_refusal_names_at_most_fifty_objects_and_counts_the_rest[cap] _____
<scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py:266: in test_the_refusal_names_at_most_fifty_objects_and_counts_the_rest
    assert logger.warning.call_args.kwargs['extra'] == {'plugin_id': 'test_source', 'objects': keys[:50], **unnamed}
E   AssertionError: assert {'plugin_id':...not_named': 0} == {'plugin_id':.../5.csv', ...]}
E     
E     Omitting 2 identical items, use -vv to show
E     Left contains 1 more item:
E     {'objects_not_named': 0}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_the_refusal_names_at_most_fifty_objects_and_counts_the_rest[cap]
============================== 1 failed in 0.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_the_refusal_names_at_most_fifty_objects_and_counts_the_rest[cap]
============================== 1 passed in 0.09s ===============================
```

```
============================== 1 passed in 0.18s ===============================
```

```
============================== 1 passed in 0.17s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (exactly 50 keys get an objects_not_named count of 0, though none were left out.).
- **real_path**: it drives the product's own code (base_ingestor.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert logger.warning.call_args.kwargs['extra'] == {...}` fails because the extra has 'objects_not_named': 0.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
