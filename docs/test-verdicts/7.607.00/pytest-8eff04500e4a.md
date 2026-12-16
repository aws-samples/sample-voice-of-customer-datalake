---
item: 7.607.00
test: voc-datalake/lambda/engineering/skills/test/test_person_version.py::test_a_persons_version_on_the_template_keeps_its_cards_effort
digest: 1abb3f425618f1ecb998b26bcac0ca088b107675839e5b8cb191848adb559f55
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 5115aaa68
tree: 434fb577fee33b55284e33da1327ae269c78df43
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/skills/test/test_person_version.py::test_a_persons_version_on_the_template_keeps_its_cards_effort
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

A person's version drops its base's effort instead of keeping it as it keeps the model and tools. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/skills/actions.py
+++ b/voc-datalake/lambda/engineering/skills/actions.py
@@ -200,1 +200,1 @@
-                          examples=_examples(body.get('examples')))
+                          examples=_examples(body.get('examples')), effort=None)  # voc-eval2 break
```

## Red

```
________ test_a_persons_version_on_the_template_keeps_its_cards_effort _________
<scratch>/voc-datalake/lambda/engineering/skills/test/test_person_version.py:59: in test_a_persons_version_on_the_template_keeps_its_cards_effort
    assert (stored.skill.content.effort, bundled_content('coordinator').effort) == ('high', 'high')
E   AssertionError: assert (None, 'high') == ('high', 'high')
E     
E     At index 0 diff: None != 'high'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/skills/test/test_person_version.py::test_a_persons_version_on_the_template_keeps_its_cards_effort
============================== 1 failed in 0.49s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/skills/test/test_person_version.py::test_a_persons_version_on_the_template_keeps_its_cards_effort
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (a person's version drops its base's effort instead of keeping it as it keeps the model and tools).
- **real_path**: it drives the product's own code (actions.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's own assert == ('high', 'high') fails: (None, 'high').
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 434fb577 at 5115aaa68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
