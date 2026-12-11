---
item: 7.284.00
test: voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_the_tenets_draft_task_lists_its_connections_packages
digest: 17313fbe02006c1f6433ea2a1294f468607afc3d2fa91b4e244ac57f10f7727f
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

The Tenets flow's understander reads every package's approved knowledge pack (`read_pack`, the board's `knowledge_packages` and `knowledge` ops): only the Tenets draft task (a step asserting tenets.recorded) may read beyond its own paths, only its run's connection, approved packs only, fenced as data, at most 50 packages listed (saying how many were left out) and 200,000 bytes a pack (refused whole above it); its opening names the packages when its skill offers read_pack; a refusal is said, a board failure raised; no other role has read_pack.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_the_tenets_draft_task_lists_its_connections_packages
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 59c4b8712, the carry's base.

## Break

No task counts as the Tenets draft (its step's assertion never read as one).

```diff
diff --git a/voc-datalake/lambda/engineering/board/api.py b/voc-datalake/lambda/engineering/board/api.py
--- a/voc-datalake/lambda/engineering/board/api.py
+++ b/voc-datalake/lambda/engineering/board/api.py
@@ -559,7 +559,7 @@
         """(item 4) ``task`` is a step's of the run's flow that asserts ``tenets.recorded``: the Tenets flow's draft,
         whose understander writes the repository's tenets from its packs. Any other task, or a run with no flow (or
         a copy that cannot be read: never widened on a guess), is not."""
-        if not task.flow_step:
+        if True:
             return False
         try:
             flow = self.flows.record.flow(WORKSPACE, run_id)
```

## Red

```
__________ test_the_tenets_draft_task_lists_its_connections_packages ___________
<scratch>/voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py:85: in test_the_tenets_draft_task_lists_its_connections_packages
    assert call(board, UNDERSTANDER, op='knowledge_packages', task_id=task_id) == (
E   assert (403, {'error...'s packages"}) == (200, {'packa...], 'more': 0})
E     
E     At index 0 diff: 403 != 200
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_the_tenets_draft_task_lists_its_connections_packages
============================== 1 failed in 0.62s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_the_tenets_draft_task_lists_its_connections_packages
============================== 1 passed in 0.60s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

- **Tests the item.** The tenets draft task lists its connections packages.
- **Real path.** The real board API (`engineering/board/api.py`), the harness's knowledge tool and opening (`runtime/harness/knowledge_tools.py`, `converse_loop.py`), its board client and role table, over the suite's board store and transports; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, listings and texts are the test's literals over its own board and packs, not values computed.
- **Fails on the break.** With the break (no task counts as the Tenets draft (its step's assertion never read as one)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/204 on voc-lead's carry of voc-mp-b's f2a9da2ab as 7.284.00 (tree 4d22fb4e, at 59c4b8712), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.284.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
