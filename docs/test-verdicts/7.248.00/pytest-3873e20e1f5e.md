---
item: 7.248.00
test: voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_a_choosing_step_produces_only_what_every_candidate_carries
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_a_choosing_step_produces_only_what_every_candidate_carries
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4f8698fd3, the carry's base.

## Break

A choosing step may produce a text not every candidate carries.

```diff
diff --git a/voc-datalake/lambda/shared/plan_schema.py b/voc-datalake/lambda/shared/plan_schema.py
--- a/voc-datalake/lambda/shared/plan_schema.py
+++ b/voc-datalake/lambda/shared/plan_schema.py
@@ -395,7 +395,7 @@
     if not texts:
         errors.append(_error('a choosing step must produce the feature_idea or custom_instructions it picks', step['id'], 'produces'))
     errors += [_error(f'every candidate of a choosing step must carry the {name} it produces', step['id'], 'produces')
-               for name in texts if any(name not in c for c in candidates)]
+               for name in texts if False]
     return errors
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_choice_rules.py F              [100%]
voc-datalake/lambda/shared/test/test_plan_choice_rules.py:56: in test_a_choosing_step_produces_only_what_every_candidate_carries
E   AssertionError: assert {'step': 's2', 'field': 'produces', 'message': 'every candidate of a choosing step must carry the custom_instructions it produces'} in [{'message': 'step s2 does not produce feature_idea', 'step': 's3', 'field': 'write.args.feature_idea'}]
E    +  where [{'message': 'step s2 does not produce feature_idea', 'step': 's3', 'field': 'write.args.feature_idea'}] = _errors({'schema': 'voc-plan/1', 'goal': 'Choose the delivery feature with the most evidence, then a PR/FAQ', 'steps': [{'id':...ghts', 'kind': 'think', 'after': ['s1'], ...}, {'id': 's3', 'pack': 'project', 'kind': 'write', 'after': ['s2'], ...}]})
E    +    where {'schema': 'voc-plan/1', 'goal': 'Choose the delivery feature with the most evidence, then a PR/FAQ', 'steps': [{'id':...ghts', 'kind': 'think', 'after': ['s1'], ...}, {'id': 's3', 'pack': 'project', 'kind': 'write', 'after': ['s2'], ...}]} = _fixture('invalid-choice-output-not-in-every-candidate')
FAILED voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_a_choosing_step_produces_only_what_every_candidate_carries
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `plan_schema.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_choice_rules.py .              [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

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

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A choosing step produces only what every candidate carries.
- **Real path.** The real plan rules (`shared/plan_schema.py`, `plan/choice-rules.ts`), the choose step and think loop, the conductor over the suite's moto tables, and the real plan card and step result; nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals and stored texts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a choosing step may produce a text not every candidate carries), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/159 on voc-lead's carry of voc-mp-e's 14c6fb99e as 7.248.00 (tree 0705a65d, at 4f8698fd3), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/159 on voc-lead's carry (tree c568332a, at 4f8698fd3): the jscpd fix moved the file's shared helpers into the plan rule kit (shared/test/plan_rule_kit.py, plan/rule-test-kit.ts), which moved its digest; its assertions are unchanged. The Break, Red and Green above are this run's.
