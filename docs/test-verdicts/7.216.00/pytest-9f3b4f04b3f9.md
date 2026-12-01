---
item: 7.216.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_shard_that_is_not_a_plain_path_is_never_taken_by_a_tool_server_or_a_continuation[a-newline]
digest: 7a8046c7a129e9fe1016735a1d81de80970f927085b9c72fecb8689d1866bcb0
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_shard_that_is_not_a_plain_path_is_never_taken_by_a_tool_server_or_a_continuation[a-newline]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

The shard is taken as given, any text (`task_shard` returns `raw` unchecked).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/board_client.py b/voc-datalake/lambda/engineering/runtime/harness/board_client.py
--- a/voc-datalake/lambda/engineering/runtime/harness/board_client.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/board_client.py
@@ -170,7 +170,7 @@
     if not isinstance(raw, str) or not raw:
         return ''
     try:
-        return check_sparse_path(raw)
+        return raw
     except RuntimeRefused:
         return ''
 
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py:465: in test_a_shard_that_is_not_a_plain_path_is_never_taken_by_a_tool_server_or_a_continuation
E   AssertionError: assert 'tests\nx' == ''
E     
E     + tests
E     + x
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_shard_that_is_not_a_plain_path_is_never_taken_by_a_tool_server_or_a_continuation[a-newline]
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `board_client.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py . [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py . [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py . [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A shard with a newline is taken by neither the tool server's environment nor a continuation's saved brief.
- **Real path.** The real harness: `build_session`, its tool server's environment and `write_notes` over moto S3, with the suite's fake board; the run's end's own `own_notes_agent` and `package_notes` read the key back.
- **Not a tautology.** The expected packages, keys, claims and log fields are the test's own literals, not values the code computed.
- **Fails on the break.** With the break (the shard is taken as given, any text (`task_shard` returns `raw` unchecked).), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a), the first record of this test: the Break, Red and Green above are this run's.
