---
item: 7.284.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py::test_read_pack_reads_a_packages_approved_pack_fenced_as_data
digest: 8092e49005d5c5ad9460b8888c0570ee8bc73e24f57551e733c027a42dba79b5
verdict: ACCEPT
evaluator: voc-eval/204
author: voc-mp-b/author
sha: 59c4b8712
tree: 4d22fb4e26b9565d88bdd437f626ed52be81cf0e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Tenets flow's understander reads every package's approved knowledge pack (`read_pack`, the board's `knowledge_packages` and `knowledge` ops): only the Tenets draft task (a step asserting tenets.recorded) may read beyond its own paths, only its run's connection, approved packs only, fenced as data, at most 50 packages listed (saying how many were left out) and 200,000 bytes a pack (refused whole above it); its opening names the packages when its skill offers read_pack; a refusal is said, a board failure raised; no other role has read_pack.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py::test_read_pack_reads_a_packages_approved_pack_fenced_as_data
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 59c4b8712, the carry's base.

## Break

read_pack returns a pack's text unfenced (not as data).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/knowledge_tools.py b/voc-datalake/lambda/engineering/runtime/harness/knowledge_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/knowledge_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/knowledge_tools.py
@@ -100,7 +100,7 @@
             return result(f'the board refused: {refused}', error=True)
         if not parts:
             return result(f'no approved knowledge pack for {raw!r} yet')
-        return result('\n'.join(context.data(f'knowledge:{package or "."}:{n}', part)
+        return result('\n'.join(str(part)
                                  for n, part in enumerate(parts, 1)))
 
     return {'read_pack': read_pack}
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py:73: in test_read_pack_reads_a_packages_approved_pack_fenced_as_data
E   AssertionError: assert 'ffd0c7fa16ddddd7' in 'Operations live in ops.py.'
E    +  where 'ffd0c7fa16ddddd7' = AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task-1', role='understander', brief=Tas...leep=<built-in function sleep>, model_wait=<engineering.runtime.harness.model_wait.ModelWait object at 0xea7577c4e270>).fence
E    +    where AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task-1', role='understander', brief=Tas...leep=<built-in function sleep>, model_wait=<engineering.runtime.harness.model_wait.ModelWait object at 0xea7577c4e270>) = AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task-1', role='und...se, stopped_for='', 
E    +      where AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task-1', role='und...se, stopped_for='', handed=[], seen_since_save=[], seed=None, seed_conflict='', seed_refused='', checkpoint_extra=None) = World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task...31/test_read_pack_
E    +  and   'Operations live in ops.py.' = ToolResult(text='Operations live in ops.py.', error=False, finished=None, checkpoint=None, paused=False).text
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py::test_read_pack_reads_a_packages_approved_pack_fenced_as_data
========================= 1 failed, 1 warning in 0.25s =========================
```

## Green

After `knowledge_tools.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py . [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Read pack reads a packages approved pack fenced as data.
- **Real path.** The real board API (`engineering/board/api.py`), the harness's knowledge tool and opening (`runtime/harness/knowledge_tools.py`, `converse_loop.py`), its board client and role table, over the suite's board store and transports; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, listings and texts are the test's literals over its own board and packs, not values computed.
- **Fails on the break.** With the break (read_pack returns a pack's text unfenced (not as data)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/204 on voc-lead's carry of voc-mp-b's f2a9da2ab as 7.284.00 (tree 4d22fb4e, at 59c4b8712), the first record of this test: the Break, Red and Green above are this run's.
