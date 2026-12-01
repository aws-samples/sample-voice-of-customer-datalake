---
item: 7.216.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_board_client.py::test_the_brief_takes_the_maps_shard_from_the_claim_a_plain_path_only[a-package]
digest: 71294b0a7f0edfdbe4e8e08865f319d218bbd89b3b0022bda45d075eda7ae01c
verdict: ACCEPT
evaluator: voc-eval/121
author: voc-mp-b/author
sha: 67141373a
tree: e02d94eddff464e512deaa74b05228e84aa02d39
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
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_board_client.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_board_client.py:141: in test_the_brief_takes_the_maps_shard_from_the_claim_a_plain_path_only
E   AssertionError: assert '' == 'tests'
E     
E     - tests
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_board_client.py::test_the_brief_takes_the_maps_shard_from_the_claim_a_plain_path_only[a-package]
========================= 1 failed, 1 warning in 0.21s =========================
```

## Green

After `board_client.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_board_client.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_board_client.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_board_client.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The brief takes the claim's shard, a plain package path, as given.
- **Real path.** The real `BoardHttp.brief` over the suite's fake board transport: the claim's edge.
- **Not a tautology.** The expected packages, keys, claims and log fields are the test's own literals, not values the code computed.
- **Fails on the break.** With the break (the brief drops the claim's shard (`shard=''`).), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a), the first record of this test: the Break, Red and Green above are this run's.
