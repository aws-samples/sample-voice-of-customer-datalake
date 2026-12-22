---
item: 7.627.00
test: voc-datalake/lambda/api/test/test_persona_gender_generation.py::TestTheGeneratedPersona::test_keeps_the_gender_it_was_generated_with_and_none_it_was_not
digest: 3f8c51bb3fe39460f02eb1696efc181f9347c2284f20bb863d6d923cb827faf8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 30e8fe5f733fa6d349793a5936af605babfc3928
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_persona_gender_generation.py::TestTheGeneratedPersona::test_keeps_the_gender_it_was_generated_with_and_none_it_was_not
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (30e8fe5f7 with 7.627.00's parts so far applied, unstaged: voc-mp-d's items 1 to 4 and the avatars, voc-mp-g's items 2, 7, 6, 3a and 3b and the canvas spec's fix, and voc-mp-e's voice items 4 and 5) at 30e8fe5f733fa6d349793a5936af605babfc3928 (tree fd23de09), the gate's own pinned command. The author's tree was not edited.

## Break

A persona item gets a gender key (None) even when the generator stated no gender. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -2839,3 +2839,3 @@
-            'name': fix_persona_name(persona.get('name', f'Persona {i+1}')),
-            # The gender the generator stated with the name (7.627.00): its avatar and its default voice follow it.
-            **({} if (gender := persona_gender(persona.get('gender'))) is None else {'gender': gender}),
+            'name': fix_persona_name(persona.get('name', f'Persona {i+1}')),
+            # The gender the generator stated with the name (7.627.00): its avatar and its default voice follow it.
+            **{'gender': persona_gender(persona.get('gender'))},
```

## Red

```
_ TestTheGeneratedPersona.test_keeps_the_gender_it_was_generated_with_and_none_it_was_not _
<scratch>/voc-datalake/lambda/api/test/test_persona_gender_generation.py:42: in test_keeps_the_gender_it_was_generated_with_and_none_it_was_not
    assert (stated[0][2].get('gender'), 'gender' in unstated[0][2]) == ('male', False)
E   AssertionError: assert ('male', True) == ('male', False)
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_persona_gender_generation.py::TestTheGeneratedPersona::test_keeps_the_gender_it_was_generated_with_and_none_it_was_not
============================== 1 failed in 1.73s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_persona_gender_generation.py::TestTheGeneratedPersona::test_keeps_the_gender_it_was_generated_with_and_none_it_was_not
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.627.00 (voice personas: the person's language, no tool-shaped captions, the persona's voice and a turn's citations after it)'s rules, the one the break above breaks (a persona item gets a gender key (None) even when the generator stated no gender).
- **real_path**: it drives the product's own code (projects.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
