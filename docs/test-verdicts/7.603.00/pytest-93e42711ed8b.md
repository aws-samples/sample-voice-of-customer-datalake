---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_silver_key_names_its_item_outright
digest: 575fff54a97fa9288d113bd46b2a9fa6558d88788bc68796ce0e16034dc4c92d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_silver_key_names_its_item_outright
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A Silver key's platform and feedback_id segments are read swapped, so it names the wrong item. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -83,1 +83,1 @@
-        platform, feedback_id = parts[1], parts[2]
+        platform, feedback_id = parts[2], parts[1]  # voc-eval2 break
```

## Red

```
__________________ test_a_silver_key_names_its_item_outright ___________________
<scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py:51: in test_a_silver_key_names_its_item_outright
    assert label_of('silver', SILVER) == ('web', 'f1')
E   AssertionError: assert ('f1', 'web') == ('web', 'f1')
E     
E     At index 0 diff: 'f1' != 'web'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_silver_key_names_its_item_outright
============================== 1 failed in 0.66s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_silver_key_names_its_item_outright
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a Silver key's platform and feedback_id segments are read swapped, so it names the wrong item.).
- **real_path**: it drives the product's own code (gone_labels.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert label_of('silver', SILVER) == ('web', 'f1')
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
