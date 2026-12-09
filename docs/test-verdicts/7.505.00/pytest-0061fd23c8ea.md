---
item: 7.505.00
test: voc-datalake/lambda/shared/test/test_migrate_close_writer.py::test_the_wired_name_read_returns_the_name_or_none
digest: a112cc12d3a4ab4f9fc747fc38e956b144405391855094a1d69683706f4e2435
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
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

3h-M3, the cut-over, slice M3-5: the opening's close, step 7's last part (an operator's script; nothing changes for anyone: run reaches it only through an opening, which needs M3-4's routes, M3-3b's…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_close_writer.py::test_the_wired_name_read_returns_the_name_or_none
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 35's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033a5de5f.

## Break

read_workspace_name answers '' instead of None without META

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -748,7 +748,7 @@
 
 def read_workspace_name(workspaces: Any, ws: str) -> str | None:
     """A workspace's name from its ``META`` (strongly consistent, the name only: M2's ``workspace_text``), or None."""
-    return m2.workspace_text(workspaces, ws, 'name')
+    return m2.workspace_text(workspaces, ws, 'name') or ''  # voc-eval break
 
 
 def read_mark_row(workspaces: Any) -> dict[str, Any] | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_close_writer.py:141: in test_the_wired_name_read_returns_the_name_or_none
E   AssertionError: assert '' is None
E    +  where '' = <function read_workspace_name at 0xf182b93a4510>(dynamodb.Table(name='voc-workspaces'), 'ws_01M9DASG65EZCWATQB7KPK20HG')
E    +    where <function read_workspace_name at 0xf182b93a4510> = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.read_workspace_name
E    +    and   'ws_01M9DASG65EZCWATQB7KPK20HG' = new_workspace_id()
FAILED voc-datalake/lambda/shared/test/test_migrate_close_writer.py::test_the_wired_name_read_returns_the_name_or_none
========================= 1 failed, 1 warning in 0.81s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py .           [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py .           [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py .           [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The wired name read returns the name or none.
- **Real path.** The real close and cut-over (scripts/workspaces/migrate_close.py, migrate_cutover.py, migrate_mark.py) against moto's tables or a recording store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (read_workspace_name answers '' instead of None without META), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.505.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
