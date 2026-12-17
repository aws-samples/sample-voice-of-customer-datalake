---
item: 7.284.00
test: voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_a_tenets_task_never_reads_another_connections_package
digest: 0db8ad2446bf8ecc41eda47a6b2055a8b342c0242132b34e6977d285511d0306
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: 4eb4d7caf
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_a_tenets_task_never_reads_another_connections_package
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 59c4b8712, the carry's base.

## Break

The Tenets draft reads a package its run's connection has no pack of.

```diff
diff --git a/voc-datalake/lambda/engineering/board/api.py b/voc-datalake/lambda/engineering/board/api.py
--- a/voc-datalake/lambda/engineering/board/api.py
+++ b/voc-datalake/lambda/engineering/board/api.py
@@ -601,7 +601,7 @@
         # its own paths or the root, as before)
         widened = package not in task.paths()
         if widened and not (self._drafts_tenets(caller.run_id, task)
-                            and package in self._packaged(caller.run_id)[:MAX_TENETS_PACKAGES]):
+                            and True):
             raise BoardError('forbidden', 'knowledge is read only for the paths of one\'s own task, or the root')
         connection = self._meta(caller.run_id).get('connection', {}).get('S', '')
         try:   # the root's pack is the knowledge store's ROOT package ('.')
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py F    [100%]
voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py:94: in test_a_tenets_task_never_reads_another_connections_package
E   assert 200 == 403
FAILED voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_a_tenets_task_never_reads_another_connections_package
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py .    [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py .    [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py .    [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

## Reasons

- **Tests the item.** A tenets task never reads another connections package.
- **Real path.** The real board API (`engineering/board/api.py`), the harness's knowledge tool and opening (`runtime/harness/knowledge_tools.py`, `converse_loop.py`), its board client and role table, over the suite's board store and transports; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, listings and texts are the test's literals over its own board and packs, not values computed.
- **Fails on the break.** With the break (the Tenets draft reads a package its run's connection has no pack of), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/204 on voc-lead's carry of voc-mp-b's f2a9da2ab as 7.284.00 (tree 4d22fb4e, at 59c4b8712), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.284.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree a3204a8a at f2bcc5d58 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 4eb4d7caf, tree a3f42673), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
