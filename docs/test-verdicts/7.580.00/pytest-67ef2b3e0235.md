---
item: 7.580.00
test: voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_each_engineering_function_url_refuses_a_write_under_the_freeze[board]
digest: 18bc5002bd1344e30b75a581150ec7c9c284bbf21c2b63f739886f648058c789
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 8df117e84
tree: 94f71b765b60ff9e8fad610299875966d171cd1f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 2b: an erasure by email reaches the engineering copies M2 makes before M3's step 7, and M1 stops declaring `family_forms` (docs/multi-workspace.md, 3g3-c; TENETS.md D5). Outside a migration nothing changes. While a default migrates, the new `-c migrationDefault` (an operator's flag for the migration's window) gives the erasure its reach; without it an erasure that would reach the engineering data fails closed, and M2's two engineering steps (an operator's script) refuse.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_each_engineering_function_url_refuses_a_write_under_the_freeze[board]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 57's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8df117e84.

## Break

The board API's function URL no longer asks write_refusal() before a write: writes go on under the freeze.

```diff
diff --git a/voc-datalake/lambda/engineering/board/api.py b/voc-datalake/lambda/engineering/board/api.py
--- a/voc-datalake/lambda/engineering/board/api.py
+++ b/voc-datalake/lambda/engineering/board/api.py
@@ -813,7 +813,7 @@
                 self._current_coordinator(caller)
             body = _object(raw_body)
             op = body.get('op')
-            if not (isinstance(op, str) and op in READ_OPS) and (refused := write_refusal()) is not None:
+            if not (isinstance(op, str) and op in READ_OPS) and (refused := None) is not None:  # voc-eval break
                 return refused   # M3's freeze, or the move before the scope is default's (engineering/freeze.py)
             direct = self._direct(caller, body)
             if direct is not None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py:47: in test_each_engineering_function_url_refuses_a_write_under_the_freeze
E   AssertionError: engineering.board.api
E   assert None
E    +  where None = <built-in method search of re.Pattern object at 0xc8861f0052f0>('"""The board API: the only way an agent changes the board (agents never write it themselves).\n\nReached through a La... validate=True).decode()\n        except (ValueError, UnicodeDecodeError):\n            return None\n    return body\n')
E    +    where <built-in method search of re.Pattern object at 0xc8861f0052f0> = re.compile('^\\s+if .*\\(refused := write_refusal\\(\\)\\) is not None:', re.MULTILINE).search
FAILED voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_each_engineering_function_url_refuses_a_write_under_the_freeze[board]
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each engineering function url refuses a write under the freeze.
- **Real path.** The real retention handler (lambda/jobs/retention/handler.py, engineering_lineage.py, agent_memory.py, engineering_actors.py, runs.py) runs over moto's tables, and the migration's own scripts (scripts/workspaces/migrate_copy.py, migrate_default.py, migration_quiet.py) and the engineering handlers they guard run as the operator runs them; only the clock, the code host and the Lambda configuration lookup are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the board API's function URL no longer asks write_refusal() before a write: writes go on under the freeze), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 57 as 7.580.00 (at 8df117e84, tree 54ab55a5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's c96f93058 and its fix b8691bb4e (as 7.601.00, a working number): this break or its refit to the fix's lines; the Red here is this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 57 at 8df117e84, staged tree 94f71b76 (voc-mp-e's helper split: `migrate_scripts.py` back as it was, the engineering steps' additions in `migrate_scripts_retention.py`), after the first record above, on the same break. The Break, Red and Green above are this run's.
