---
item: 7.182.00
test: voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py::test_the_stores_keep_the_sub_alone
digest: 3031c80d0b618e5c8aeed59f75dd7d6cd02e10f086a0ab5a5f31b995910ff614
verdict: ACCEPT
evaluator: voc-eval/50
author: voc-mp-b/author
sha: c0f32e83c
tree: b7e871ec88e808fd1a4dce585b745f1558ad7059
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's staged tree (b7e871ec, voc-mp-n; nothing unstaged), on Python 3.15.2, one test at a time. The author's tree was not edited. Recorded at c0f32e83c, as voc-lead asked.

## Break

An approval records the approver by the user pool's name instead of the sub (the design this item set aside).

```diff
diff --git a/voc-datalake/lambda/shared/agents_engineering_knowledge_routes.py b/voc-datalake/lambda/shared/agents_engineering_knowledge_routes.py
--- a/voc-datalake/lambda/shared/agents_engineering_knowledge_routes.py
+++ b/voc-datalake/lambda/shared/agents_engineering_knowledge_routes.py
@@ -173,7 +173,8 @@
 
 def _person(caller: Caller) -> Any:
     from engineering.knowledge.store import Actor
-    return Actor(caller.subject, 'person', admin=True)
+    from shared.person_names import resolver
+    return Actor(resolver().names([caller.subject]).get(caller.subject) or caller.subject, 'person', admin=True)
 
 
 def _named(views: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py F [100%]
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py:101: in test_the_stores_keep_the_sub_alone
E   assert 'Ada Example' not in "[{'pk': {'S...25+00:00'}}]"
E     
E     'Ada Example' is contained here:
E     ?           ^^^                                                                                                                                                                                                                                                                                                                                                                                           
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py::test_the_stores_keep_the_sub_alone
========================= 1 failed, 1 warning in 0.83s =========================
```

## Green

After `agents_engineering_knowledge_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py . [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py . [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_names.py . [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** After a pack is approved and a tenets version accepted, and every answer read, no stored row may hold a name. A guard: before this release nothing named anyone, so it pins that the names stay read-time only.
- **Real path.** The Agents API's knowledge and tenets routes run end to end over moto tables (the store edge); the user pool's look-up is a stand-in at `person_names`' edge.
- **Not a tautology.** The names, subs and statuses are literals of the test, and the rows are read back from the tables.
- **Fails on the break.** With the name recorded as the approver, the stored rows hold it (line 101).
- **Stable.** Green 3/3 after the restore (and its file, 6 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
