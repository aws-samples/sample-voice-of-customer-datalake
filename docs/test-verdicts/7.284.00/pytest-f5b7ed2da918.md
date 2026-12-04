---
item: 7.284.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py::test_the_board_client_lists_the_packages_of_its_own_task_only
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py::test_the_board_client_lists_the_packages_of_its_own_task_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 59c4b8712, the carry's base.

## Break

The board client lists the packages of any task, not only its own.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/board_client.py b/voc-datalake/lambda/engineering/runtime/harness/board_client.py
--- a/voc-datalake/lambda/engineering/runtime/harness/board_client.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/board_client.py
@@ -476,8 +476,6 @@
     def packages(self, *, run_id: str, task_id: str) -> list[str]:
         """(item 4) The board's ``knowledge_packages``: the packages of the run's connection with a pack, for the
         Tenets flow's draft task (any other task is refused: ``BoardRefused``)."""
-        if (run_id, task_id) != (self.run_id, self.task_id):
-            raise ValueError('the harness reads the knowledge of its own task only')
         answer = self.transport.post({'op': 'knowledge_packages', 'task_id': task_id})
         listed = answer.get('packages')
         return [path for path in listed if isinstance(path, str)] if isinstance(listed, list) else []
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py:148: in test_the_board_client_lists_the_packages_of_its_own_task_only
E   Failed: DID NOT RAISE ValueError
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py::test_the_board_client_lists_the_packages_of_its_own_task_only
========================= 1 failed, 1 warning in 0.25s =========================
```

## Green

After `board_client.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py . [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py . [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_read_pack.py . [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The board client lists the packages of its own task only.
- **Real path.** The real board API (`engineering/board/api.py`), the harness's knowledge tool and opening (`runtime/harness/knowledge_tools.py`, `converse_loop.py`), its board client and role table, over the suite's board store and transports; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, listings and texts are the test's literals over its own board and packs, not values computed.
- **Fails on the break.** With the break (the board client lists the packages of any task, not only its own), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/204 on voc-lead's carry of voc-mp-b's f2a9da2ab as 7.284.00 (tree 4d22fb4e, at 59c4b8712), the first record of this test: the Break, Red and Green above are this run's.
