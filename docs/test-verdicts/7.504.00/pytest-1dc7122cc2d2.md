---
item: 7.504.00
test: voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_dry_run_says_what_it_would_change_and_writes_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_dry_run_says_what_it_would_change_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 35's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033a5de5f.

## Break

the dry run's outcome reads 'opened' whatever apply is

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_open_writes.py b/voc-datalake/scripts/workspaces/migrate_open_writes.py
--- a/voc-datalake/scripts/workspaces/migrate_open_writes.py
+++ b/voc-datalake/scripts/workspaces/migrate_open_writes.py
@@ -231,7 +231,7 @@
     report['links'] = {name: links[name] for name in ('read', 'dropped') if name in links}
     if links.get('status') != 'ready':
         return {**report, 'status': 'stopped', 'reason': links.get('reason'), 'stopped_at': routes.DROP_SAVED_LINKS}
-    return {**report, 'status': 'ready', 'outcome': 'opened' if apply else 'would_open'}
+    return {**report, 'status': 'ready', 'outcome': 'opened'}  # voc-eval break
 
 
 def dynamodb_store(resource: Any, tables: Mapping[str, str], workspaces_table: str, *,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_open_writes.py:124: in test_a_dry_run_says_what_it_would_change_and_writes_nothing
E   AssertionError: assert ('ready', 'opened') == ('ready', 'would_open')
E     
E     At index 1 diff: 'opened' != 'would_open'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_dry_run_says_what_it_would_change_and_writes_nothing
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `migrate_open_writes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A dry run says what it would change and writes nothing.
- **Real path.** The real open-writes engine (scripts/workspaces/migrate_open_writes.py) against moto's tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the dry run's outcome reads 'opened' whatever apply is), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.504.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
