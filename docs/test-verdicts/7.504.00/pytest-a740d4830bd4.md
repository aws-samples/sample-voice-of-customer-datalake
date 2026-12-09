---
item: 7.504.00
test: voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_pause_whose_pauser_retention_took_off_is_restored_without_one
digest: 4f8501b9a947edf2bf1eec36876e4c007690cf9ee1ddebd1a3109d0f7676c618
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: 033a5de5f
tree: ea9696eec862c28f09e85e0bed3b5c5a13d20a26
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, slice M3-5a: the open-writes steps' engine, with no caller yet (voc-mp-e's 11:0x split; M3-5 wires it into the cut-over's run).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_pause_whose_pauser_retention_took_off_is_restored_without_one
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 35's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033a5de5f.

## Break

a kept pause without its pauser is restored with paused_by 'migration'

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_open_writes.py b/voc-datalake/scripts/workspaces/migrate_open_writes.py
--- a/voc-datalake/scripts/workspaces/migrate_open_writes.py
+++ b/voc-datalake/scripts/workspaces/migrate_open_writes.py
@@ -256,9 +256,9 @@
             values[':kept'] = dict(kept)
             held += ' AND #kept = :kept'
             for part, field in (('at', 'paused_at'), ('by', 'paused_by')):
-                if isinstance(kept.get(part), str) and kept[part]:
+                if part == 'by' or isinstance(kept.get(part), str) and kept[part]:  # voc-eval break
                     names[f'#{field}'] = field
-                    values[f':{field}'] = kept[part]
+                    values[f':{field}'] = kept.get(part) or MIGRATION_ACTOR  # voc-eval break
                     sets.append(f'#{field} = :{field}')
         return _written(lambda: agents.update_item(
             Key=key, UpdateExpression=f"SET {', '.join(sets)} REMOVE #mark, #kept", ConditionExpression=held,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_open_writes.py:198: in test_a_pause_whose_pauser_retention_took_off_is_restored_without_one
E   AssertionError: assert (True, True, ...+00:00', True) == (True, True, ...00:00', False)
E     
E     At index 3 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_pause_whose_pauser_retention_took_off_is_restored_without_one
========================= 1 failed, 1 warning in 0.70s =========================
```

## Green

After `migrate_open_writes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A pause whose pauser retention took off is restored without one.
- **Real path.** The real open-writes engine (scripts/workspaces/migrate_open_writes.py) against moto's tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a kept pause without its pauser is restored with paused_by 'migration'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.504.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
