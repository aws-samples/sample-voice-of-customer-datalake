---
item: 7.248.00
test: voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_the_contract_names_the_two_fields_a_choice_may_fill
digest: fcdc940ed53320825564d904d0bdb645cbecdf4f8b3e081f9b26848a614d7e5a
verdict: ACCEPT
evaluator: voc-eval2/1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_the_contract_names_the_two_fields_a_choice_may_fill
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4f8698fd3, the carry's base.

## Break

The contract's choice fields are read without generate_personas' custom_instructions.

```diff
diff --git a/voc-datalake/lambda/shared/plan_schema.py b/voc-datalake/lambda/shared/plan_schema.py
--- a/voc-datalake/lambda/shared/plan_schema.py
+++ b/voc-datalake/lambda/shared/plan_schema.py
@@ -51,7 +51,7 @@
 # The output a think step's answer is keyed under when it declares no ``produces``.
 THINK_DEFAULT_OUTPUT: Final[str] = CONTRACT['think_default_output']
 # A choosing step's texts may fill only these fields, each from the output of the same name (choice-rules.ts).
-CHOICE_FIELDS: Final[dict[str, list[str]]] = CONTRACT['choice_fields']
+CHOICE_FIELDS: Final[dict[str, list[str]]] = {t: f for t, f in CONTRACT['choice_fields'].items() if t != 'generate_personas'}
 CHOICE_OUTPUTS: Final[tuple[str, ...]] = tuple(CONTRACT['choice_outputs'])
 # Each choice text → the one tool whose field of the same name it fills.
 _CHOICE_TOOL: Final = {field: tool for tool, fields in CHOICE_FIELDS.items() for field in fields}
```

## Red

```
___________ test_the_contract_names_the_two_fields_a_choice_may_fill ___________
<scratch>/voc-datalake/lambda/shared/test/test_plan_choice_rules.py:28: in test_the_contract_names_the_two_fields_a_choice_may_fill
    assert CHOICE_FIELDS == {'generate_document': ['feature_idea'], 'generate_personas': ['custom_instructions']}
E   AssertionError: assert {'generate_do...eature_idea']} == {'generate_do...nstructions']}
E     
E     Omitting 1 identical items, use -vv to show
E     Right contains 1 more item:
E     {'generate_personas': ['custom_instructions']}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_the_contract_names_the_two_fields_a_choice_may_fill
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_plan_choice_rules.py::test_the_contract_names_the_two_fields_a_choice_may_fill
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **Tests the item.** The contract names the two fields a choice may fill.
- **Real path.** The real plan rules (`shared/plan_schema.py`, `plan/choice-rules.ts`), the choose step and think loop, the conductor over the suite's moto tables, and the real plan card and step result; nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals and stored texts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the contract's choice fields are read without generate_personas' custom_instructions), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/159 on voc-lead's carry of voc-mp-e's 14c6fb99e as 7.248.00 (tree 0705a65d, at 4f8698fd3), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/159 on voc-lead's carry (tree c568332a, at 4f8698fd3): the jscpd fix moved the file's shared helpers into the plan rule kit (shared/test/plan_rule_kit.py, plan/rule-test-kit.ts), which moved its digest; its assertions are unchanged. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.248.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
