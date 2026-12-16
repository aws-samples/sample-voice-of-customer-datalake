---
item: 7.607.00
test: voc-datalake/lambda/engineering/skills/test/test_store_card_effort.py::test_the_effort_is_a_persons_field_and_a_coachs_answer_never_names_it
digest: 0e69f000fac1861f540ff852c50dee89cd5cbefc48159887748ebc30096c8c2b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan (the owner's item of 2026-12-14; train 61, voc-lead's 13:51 and 14:11).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/skills/test/test_store_card_effort.py::test_the_effort_is_a_persons_field_and_a_coachs_answer_never_names_it
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The effort is no longer a person-only field, so a coach's answer naming it is refused only as an unknown field. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/skills/model.py
+++ b/voc-datalake/lambda/engineering/skills/model.py
@@ -59,1 +59,1 @@
-PERSON_ONLY_FIELDS: Final = ('tool_policy', 'model', 'harness', 'effort')
+PERSON_ONLY_FIELDS: Final = ('tool_policy', 'model', 'harness')  # voc-eval2 break
```

## Red

```
____ test_the_effort_is_a_persons_field_and_a_coachs_answer_never_names_it _____
<scratch>/voc-datalake/lambda/engineering/skills/test/test_store_card_effort.py:34: in test_the_effort_is_a_persons_field_and_a_coachs_answer_never_names_it
    with pytest.raises(CoachError, match='the answer would change effort: only a person changes it'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: Regex pattern did not match.
E     Expected regex: 'the answer would change effort: only a person changes it'
E     Actual message: "the answer has exactly ['examples', 'expected_case', 'instructions', 'why'] (unknown: ['effort'], missing: [])"
FAILED <scratch>/voc-datalake/lambda/engineering/skills/test/test_store_card_effort.py::test_the_effort_is_a_persons_field_and_a_coachs_answer_never_names_it
============================== 1 failed in 0.26s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/skills/test/test_store_card_effort.py::test_the_effort_is_a_persons_field_and_a_coachs_answer_never_names_it
============================== 1 passed in 0.25s ===============================
```

```
============================== 1 passed in 0.23s ===============================
```

```
============================== 1 passed in 0.23s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the effort is no longer a person-only field, so a coach's answer naming it is refused only as an unknown field).
- **real_path**: it drives the product's own code (model.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: pytest.raises(CoachError, match='the answer would change effort: only a person changes it') in the test fails on its regex (the message is 'the answer has exactly ... unknown: ['effort'] ...').
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
