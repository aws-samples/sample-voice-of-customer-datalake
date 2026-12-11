---
item: 7.182.00
test: voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py::test_the_stores_keep_the_sub_alone
digest: 4e1da1fa4a57fc2a9ac3d575bd44b072a2e67cec68cf8e7e36b42158423d91f3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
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

KB-1 P3: the setup guide counts the Understand and Tenets review steps ("x of 6"), and who approved a knowledge pack or decided a tenets version is named by the user pool's name at read time, never stored: the stores keep the sub, and with no name (an unknown or erased person, a failed look-up) the answer stands with the sub.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py::test_the_stores_keep_the_sub_alone
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f4f68aac1, the carry's base.

## Break

An approval records the approver by the user pool's name instead of the sub (the design this item set aside).

```diff
diff --git a/voc-datalake/lambda/shared/agents_engineering_knowledge_routes.py b/voc-datalake/lambda/shared/agents_engineering_knowledge_routes.py
--- a/voc-datalake/lambda/shared/agents_engineering_knowledge_routes.py
+++ b/voc-datalake/lambda/shared/agents_engineering_knowledge_routes.py
@@ -176,7 +176,8 @@
 
 def _person(caller: Caller) -> Any:
     from engineering.knowledge.store import Actor
-    return Actor(caller.subject, 'person', admin=True)
+    from shared.person_names import resolver
+    return Actor(resolver().names([caller.subject]).get(caller.subject) or caller.subject, 'person', admin=True)
 
 
 def _named(views: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
```

## Red

```
______________________ test_the_stores_keep_the_sub_alone ______________________
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py:116: in test_the_stores_keep_the_sub_alone
    assert NAME not in repr(items)
E   assert 'Ada Example' not in "[{'pk': {'S...23+00:00'}}]"
E     
E     'Ada Example' is contained here:
E     ?           ^^^                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                ...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py::test_the_stores_keep_the_sub_alone
============================== 1 failed in 1.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py::test_the_stores_keep_the_sub_alone
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 1.14s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

## Reasons

- **Tests the item.** After a pack is approved and a tenets version accepted, and every answer read, no stored row may hold a name. A guard: before this release nothing named anyone, so it pins that the names stay read-time only.
- **Real path.** The Agents API's knowledge and tenets routes run end to end over moto tables (the store edge); the user pool's look-up is a stand-in at `person_names`' edge.
- **Not a tautology.** The names, subs and statuses are literals of the test, and the rows are read back from the tables.
- **Fails on the break.** With the name recorded as the approver, the stored rows hold it (line 116).
- **Stable.** Green 3/3 after the restore (and its file, 6 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/116 on the carry of voc-mp-b's 4b2f8e1ae as 7.213.02 (tree b9be0b35, at f4f68aac1): three tests added to this file moved its digest, this test's body unchanged; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.182.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
