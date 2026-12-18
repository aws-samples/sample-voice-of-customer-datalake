---
item: 7.216.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_board_client.py::test_the_brief_takes_the_maps_shard_from_the_claim_a_plain_path_only[a-package]
digest: e0d410824a0fab1b9db7ea378e2218d17ec33439fa606fcba6446a78b9746f7d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A mapper's notes go under its task's package: the board's claim names the map's shard, which the brief takes as a plain repository path only (as do the tool server's environment and a continuation's saved brief), and write_notes writes under it whatever package the model types, saying so when it overrides. In the session path a shard's notes labelled the root `.` are its package's own, while a note citing only code outside the package is still dropped. The run's end logs a mapper task whose notes are not under its package's key, every fanned-out package left with no notes of its own, and a package whose notes were all dropped, with why.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_board_client.py::test_the_brief_takes_the_maps_shard_from_the_claim_a_plain_path_only[a-package]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

The brief drops the claim's shard (`shard=''`).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/board_client.py b/voc-datalake/lambda/engineering/runtime/harness/board_client.py
--- a/voc-datalake/lambda/engineering/runtime/harness/board_client.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/board_client.py
@@ -227,7 +227,7 @@
                          instructions=instructions if isinstance(instructions, str) else json.dumps(spec,
                                                                                                     sort_keys=True),
                          patch=patch if isinstance(patch, str) else '',
-                         seed_key=seeded if isinstance(seeded, str) else '', shard=task_shard(task.get('shard')),
+                         seed_key=seeded if isinstance(seeded, str) else '', shard='',
                          **run_facts(run))
 
     def heartbeat(self, *, run_id: str, task_id: str, agent_id: str) -> None:
```

## Red

```
_ test_the_brief_takes_the_maps_shard_from_the_claim_a_plain_path_only[a-package] _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_board_client.py:141: in test_the_brief_takes_the_maps_shard_from_the_claim_a_plain_path_only
    assert BoardHttp(Board([claimed]), RUN, 'task-1', 3).brief(run_id=RUN, task_id='task-1').shard == taken
E   AssertionError: assert '' == 'tests'
E     
E     - tests
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_board_client.py::test_the_brief_takes_the_maps_shard_from_the_claim_a_plain_path_only[a-package]
============================== 1 failed in 0.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_board_client.py::test_the_brief_takes_the_maps_shard_from_the_claim_a_plain_path_only[a-package]
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

## Reasons

- **Tests the item.** The brief takes the claim's shard, a plain package path, as given.
- **Real path.** The real `BoardHttp.brief` over the suite's fake board transport: the claim's edge.
- **Not a tautology.** The expected packages, keys, claims and log fields are the test's own literals, not values the code computed.
- **Fails on the break.** With the break (the brief drops the claim's shard (`shard=''`).), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.216.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
