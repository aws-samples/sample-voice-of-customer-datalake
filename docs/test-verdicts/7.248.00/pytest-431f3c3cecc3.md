---
item: 7.248.00
test: voc-datalake/lambda/agents/test/test_plan_choice_conductor.py::test_a_pick_outside_the_list_or_edited_text_is_refused_before_the_prfaq_runs[outputs0-The choosing step picked loyalty, which is not one of its approved options.]
digest: 79a6b59f12b379930d00279a927a4e902f31a6f803bc902963d0347189eb520e
verdict: ACCEPT
evaluator: voc-eval/164
author: voc-mp-e/author
sha: 7ee7d0a6f
tree: 939c72e4fa8ba1f1ab2659cae719364b84cb30ed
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/agents/test/test_plan_choice_conductor.py::test_a_pick_outside_the_list_or_edited_text_is_refused_before_the_prfaq_runs[outputs0-The choosing step picked loyalty, which is not one of its approved options.]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4f8698fd3, the carry's base.

## Break

A refused pick fails the step for another try, not for good.

```diff
diff --git a/voc-datalake/lambda/agents/conductor/plan_execution.py b/voc-datalake/lambda/agents/conductor/plan_execution.py
--- a/voc-datalake/lambda/agents/conductor/plan_execution.py
+++ b/voc-datalake/lambda/agents/conductor/plan_execution.py
@@ -228,7 +228,7 @@
         # A pick outside the approved list, or text that is not the approved candidate's: never recorded, never used.
         logger.error('A choosing step answered outside its approved candidates',
                      extra={'plan_id': state.plan_id, 'step_id': step_id})
-        return _record_failed(state, step_id, refusal)
+        return _record_failed(state, step_id, refusal, retry=True)
     outputs = _outputs(definition, result.get('outputs'))
     if chosen is not None:
         outputs = _choice_outputs(definition, chosen, result.get('outputs'), outputs)
```

## Red

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_choice_conductor.py F          [100%]
voc-datalake/lambda/agents/test/test_plan_choice_conductor.py:98: in test_a_pick_outside_the_list_or_edited_text_is_refused_before_the_prfaq_runs
E   AssertionError: assert 'needs_approval' == 'failed'
E     
E     - failed
E     + needs_approval
FAILED voc-datalake/lambda/agents/test/test_plan_choice_conductor.py::test_a_pick_outside_the_list_or_edited_text_is_refused_before_the_prfaq_runs[outputs0-The choosing step picked loyalty, which is not one of its approved options.]
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `plan_execution.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_choice_conductor.py .          [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_choice_conductor.py .          [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_choice_conductor.py .          [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A pick outside the list or edited text is refused before the prfaq runs.
- **Real path.** The real plan rules (`shared/plan_schema.py`, `plan/choice-rules.ts`), the choose step and think loop, the conductor over the suite's moto tables, and the real plan card and step result; nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals and stored texts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a refused pick fails the step for another try, not for good), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/159 on voc-lead's carry of voc-mp-e's 14c6fb99e as 7.248.00 (tree 0705a65d, at 4f8698fd3), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/164 on voc-lead's carry of 7.252.00 (tree 939c72e4, at 7ee7d0a6f): the release reshapes tests in this file (3387716d0: the cross-agent wait test, the choice refusals' status asserted before their error), which moved its digest. The Break, Red and Green above are this run's.
