---
item: 7.182.00
test: voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py::test_no_name_leaves_the_sub_and_the_answer_stands[a failed look-up]
digest: 4a00690d519884172361c5b4ec2a9f99dbc283d367777e1b64725128f173f7b9
verdict: ACCEPT
evaluator: voc-eval/116
author: voc-mp-b/author
sha: f4f68aac1
tree: b9be0b355052d2658cb309eafe1f8b829ea633bd
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

KB-1 P3: the setup guide counts the Understand and Tenets review steps ("x of 6"), and who approved a knowledge pack or decided a tenets version is named by the user pool's name at read time, never stored: the stores keep the sub, and with no name (an unknown or erased person, a failed look-up) the answer stands with the sub.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py::test_no_name_leaves_the_sub_and_the_answer_stands[a failed look-up]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f4f68aac1, the carry's base.

## Break

When there is no name, the answer's sub is replaced by it (`view[key]` set to the missing name).

```diff
diff --git a/voc-datalake/lambda/shared/agents_engineering_knowledge_routes.py b/voc-datalake/lambda/shared/agents_engineering_knowledge_routes.py
--- a/voc-datalake/lambda/shared/agents_engineering_knowledge_routes.py
+++ b/voc-datalake/lambda/shared/agents_engineering_knowledge_routes.py
@@ -189,7 +189,7 @@
         logger.warning('Left approver names out: the names could not be read')
         names = {}
     for view in views:
-        view[f'{key}_name'] = names.get(view.get(key) or '')
+        view[f'{key}_name'] = view[key] = names.get(view.get(key) or '')
     return views
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py F [100%]
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py:106: in test_no_name_leaves_the_sub_and_the_answer_stands
E   AssertionError: assert (None, None) == ('admin-sub', None)
E     
E     At index 0 diff: None != 'admin-sub'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py::test_no_name_leaves_the_sub_and_the_answer_stands[a failed look-up]
========================= 1 failed, 1 warning in 0.92s =========================
```

## Green

After `agents_engineering_knowledge_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py . [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py . [100%]
========================= 1 passed, 1 warning in 1.00s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py . [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With the look-up failing, every answer must still carry the approver's or decider's sub and no name.
- **Real path.** The Agents API's knowledge and tenets routes run end to end over moto tables (the store edge); the user pool's look-up is a stand-in at `person_names`' edge.
- **Not a tautology.** The names, subs and statuses are literals of the test, and the rows are read back from the tables.
- **Fails on the break.** With the sub replaced by the missing name, the answer has no sub (line 106).
- **Stable.** Green 3/3 after the restore (and its file, 6 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/116 on the carry of voc-mp-b's 4b2f8e1ae as 7.213.02 (tree b9be0b35, at f4f68aac1): three tests added to this file moved its digest, this test's body unchanged; the Break, Red and Green above are this run's.
