---
item: 7.248.00
test: voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_a_chosen_text_fills_its_field_whole_never_a_part_of_it
digest: f7bb1eac828ce1bb45f86b7b7da7ede724d32c5980e683f9819021de0dc961a6
verdict: ACCEPT
evaluator: voc-eval/159
author: voc-mp-e/author
sha: 4f8698fd3
tree: c568332aeb657e1fdde8b666b4ff9b8d930d3f16
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan can let one step pick among options the user approved: a choosing step (a think step with `choose_from`, 2-8 candidates with distinct ids, each an approved feature idea or persona instructions with no placeholder) reads the feedback and picks one with `choose_candidate` (an enum of the ids); it outputs the candidate's approved text, its id and the model's reason, and a pick outside the list, an edited text or no pick fails it for good; its text fills only the one field it was written for, whole; the conductor checks the pick again and stores the approved text as written; the plan card shows every candidate in full and the finished step labels the pick, its text and the reason, each as written.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_a_chosen_text_fills_its_field_whole_never_a_part_of_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4f8698fd3, the carry's base.

## Break

(Python) A chosen text fills a part of its field too.

```diff
diff --git a/voc-datalake/lambda/shared/plan_schema.py b/voc-datalake/lambda/shared/plan_schema.py
--- a/voc-datalake/lambda/shared/plan_schema.py
+++ b/voc-datalake/lambda/shared/plan_schema.py
@@ -413,7 +413,7 @@
     owner = _CHOICE_TOOL.get(output)
     if owner is None:
         return _UNDECIDED
-    if tool == owner and path == (output,):
+    if tool == owner and path[:1] == (output,):
         return None
     return f'the {output} a choosing step outputs may only fill {owner}.{output}'
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_choice_rules.py F              [100%]
voc-datalake/lambda/shared/test/test_plan_choice_rules.py:84: in test_a_chosen_text_fills_its_field_whole_never_a_part_of_it
E   AssertionError: assert [] == [{'step': 's3...eature_idea'}]
E     
E     Right contains one more item: {'step': 's3', 'field': 'write.args.feature_idea.0', 'message': 'the feature_idea a choosing step outputs may only fill generate_document.feature_idea'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_a_chosen_text_fills_its_field_whole_never_a_part_of_it
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `plan_schema.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_choice_rules.py .              [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_choice_rules.py .              [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_choice_rules.py .              [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A chosen text fills its field whole never a part of it.
- **Real path.** The real plan rules (`shared/plan_schema.py`, `plan/choice-rules.ts`), the choose step and think loop, the conductor over the suite's moto tables, and the real plan card and step result; nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals and stored texts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break ((Python) A chosen text fills a part of its field too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/159 on voc-lead's carry of voc-mp-e's 14c6fb99e as 7.248.00 (tree 0705a65d, at 4f8698fd3), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/159 on voc-lead's carry (tree c568332a, at 4f8698fd3): the jscpd fix moved the file's shared helpers into the plan rule kit (shared/test/plan_rule_kit.py, plan/rule-test-kit.ts), which moved its digest; its assertions are unchanged. The Break, Red and Green above are this run's.
