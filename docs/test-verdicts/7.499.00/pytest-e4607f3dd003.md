---
item: 7.499.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestAnEndedRunThePersonActedOn::test_every_place_naming_them_names_the_marker_and_nothing_else_moves
digest: 25ac81192868a0cc18e4aaef432332d4002f5a805d1c0f78174e082d9406febf
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 740b2ee67
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The D5 bug rows, part 3 (the owner's decision of 2026-12-08, option C): an erasure by email de-identifies the ended engineering runs the person started or acted on, the person's id only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestAnEndedRunThePersonActedOn::test_every_place_naming_them_names_the_marker_and_nothing_else_moves
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 34's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 740b2ee67.

## Break

a board value human:<sub> becomes the bare marker erased:person instead of human:erased:person

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -238,7 +238,7 @@
     if value in people:
         return ERASED_ACTOR
     if value.startswith(PERSON_PREFIX) and value.removeprefix(PERSON_PREFIX) in people:
-        return f'{PERSON_PREFIX}{ERASED_ACTOR}'
+        return ERASED_ACTOR  # voc-eval break
     return None
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py:174: in test_every_place_naming_them_names_the_marker_and_nothing_else_moves
E   AssertionError: assert {'CHILD#01JE0...d', ...}, ...} == {'CHILD#01JE0...d', ...}, ...}
E     
E     Omitting 8 identical items, use -vv to show
E     Differing items:
E     {'GO#person': {'pk': 'WS#default#RUN#01JE0000000000000000000001', 'sk': 'GO#person', 'kind': 'person_go', 'by': 'erased:person', ...}} != {'GO#person': {'pk': 'WS#default#RUN#01JE0000000000000000000001', 'sk': 'GO#person', 'kind': 'person_go', 'by': 'human:erased:person', ...}}
E     {'TASK#coordinate': {'pk': 'WS#default#RUN#01JE0000000000000000000001', 'sk': 'TASK#coordinate', 'task_id': 'coordinate', 'role': 'coordinator', ...}} != {'TASK#coordinate': {'pk': 'WS#default#RUN#01JE0000000000000000000001', 'sk': 'TASK#c...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py::TestAnEndedRunThePersonActedOn::test_every_place_naming_them_names_the_marker_and_nothing_else_moves
```

## Green

After `engineering_actors.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.93s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actor_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every place naming them names the marker and nothing else moves.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a board value human:<sub> becomes the bare marker erased:person instead of human:erased:person), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.499.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
