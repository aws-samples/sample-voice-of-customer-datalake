---
item: 7.602.00
test: voc-datalake/lambda/aggregator/test/test_text_score.py::test_text_no_n_could_hold_is_returned_unchanged[n/a]
digest: b2a8fd2d4f73279f4bc95fab4f833918693bf9f3036cd755373dcea1fbabd192
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The aggregator failed every record of a re-imported CSV (from a user's report and patch; the owner's yes, 12-15): the Dashboard stayed empty while enrichment succeeded.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/aggregator/test/test_text_score.py::test_text_no_n_could_hold_is_returned_unchanged[n/a]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

text no N could hold read as 0 instead of failing its own record In the scratch tree:

```diff
--- a/voc-datalake/lambda/aggregator/handler.py
+++ b/voc-datalake/lambda/aggregator/handler.py
@@ -1134,1 +1134,1 @@
-    return stored if parsed is None else parsed
+    return Decimal('0') if parsed is None else parsed
```

## Red

```
_____________ test_text_no_n_could_hold_is_returned_unchanged[n/a] _____________
<scratch>/voc-datalake/lambda/aggregator/test/test_text_score.py:127: in test_text_no_n_could_hold_is_returned_unchanged
    assert handler._image_score({'sentiment_score': score}) == score
E   AssertionError: assert Decimal('0') == 'n/a'
E    +  where Decimal('0') = <function _image_score at 0xf4bb0fec7b60>({'sentiment_score': 'n/a'})
E    +    where <function _image_score at 0xf4bb0fec7b60> = <module 'aggregator.handler' from '<scratch>/voc-datalake/lambda/aggregator/handler.py'>._image_score
FAILED <scratch>/voc-datalake/lambda/aggregator/test/test_text_score.py::test_text_no_n_could_hold_is_returned_unchanged[n/a]
============================== 1 failed in 0.93s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/aggregator/test/test_text_score.py::test_text_no_n_could_hold_is_returned_unchanged[n/a]
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.602.00's's rules, the one the break above breaks (text no N could hold read as 0 instead of failing its own record).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert Decimal('0') == 'n/a')
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
