---
item: 7.248.00
test: voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_only_a_choosing_step_produces_choice
digest: fcdc940ed53320825564d904d0bdb645cbecdf4f8b3e081f9b26848a614d7e5a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_only_a_choosing_step_produces_choice
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4f8698fd3, the carry's base.

## Break

Any step may produce `choice`, not only a choosing step.

```diff
diff --git a/voc-datalake/lambda/shared/plan_schema.py b/voc-datalake/lambda/shared/plan_schema.py
--- a/voc-datalake/lambda/shared/plan_schema.py
+++ b/voc-datalake/lambda/shared/plan_schema.py
@@ -385,7 +385,7 @@
     produces; any other step may not produce ``choice``."""
     if not _is_choosing(step):
         produces = step.get('produces') or []
-        return [_error('only a choosing step produces choice', step['id'], 'produces')] if 'choice' in produces else []
+        return []
     candidates = [c for c in step['think']['choose_from'] if isinstance(c, dict)]
     ids = [c.get('id') for c in candidates]
     errors = [_error(f'candidate id {i} is used more than once', step['id'], 'think.choose_from')
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_choice_rules.py F              [100%]
voc-datalake/lambda/shared/test/test_plan_choice_rules.py:106: in test_only_a_choosing_step_produces_choice
E   AssertionError: assert {'step': 's2', 'field': 'produces', 'message': 'only a choosing step produces choice'} in [{'message': 'step s2 does not produce feature_idea', 'step': 's3', 'field': 'write.args.feature_idea'}]
E    +  where [{'message': 'step s2 does not produce feature_idea', 'step': 's3', 'field': 'write.args.feature_idea'}] = _errors({'schema': 'voc-plan/1', 'goal': 'Choose the delivery feature with the most evidence, then a PR/FAQ', 'steps': [{'id':...ghts', 'kind': 'think', 'after': ['s1'], ...}, {'id': 's3', 'pack': 'project', 'kind': 'write', 'after': ['s2'], ...}]})
FAILED voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_only_a_choosing_step_produces_choice
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `plan_schema.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_choice_rules.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_choice_rules.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_choice_rules.py .              [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Only a choosing step produces choice.
- **Real path.** The real plan rules (`shared/plan_schema.py`, `plan/choice-rules.ts`), the choose step and think loop, the conductor over the suite's moto tables, and the real plan card and step result; nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals and stored texts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (any step may produce `choice`, not only a choosing step), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/159 on voc-lead's carry of voc-mp-e's 14c6fb99e as 7.248.00 (tree 0705a65d, at 4f8698fd3), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/159 on voc-lead's carry (tree c568332a, at 4f8698fd3): the jscpd fix moved the file's shared helpers into the plan rule kit (shared/test/plan_rule_kit.py, plan/rule-test-kit.ts), which moved its digest; its assertions are unchanged. The Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.248.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
