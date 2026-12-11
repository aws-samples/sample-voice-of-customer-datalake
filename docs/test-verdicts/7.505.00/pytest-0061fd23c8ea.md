---
item: 7.505.00
test: voc-datalake/lambda/shared/test/test_migrate_close_writer.py::test_the_wired_name_read_returns_the_name_or_none
digest: f247efe73eb4f196f4e26ccacef102168e580b28117e3330879636c788b6766e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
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
@@ -920,7 +920,7 @@
 
 def read_workspace_name(workspaces: Any, ws: str) -> str | None:
     """A workspace's name from its ``META`` (strongly consistent, the name only: M2's ``workspace_text``), or None."""
-    return m2.workspace_text(workspaces, ws, 'name')
+    return m2.workspace_text(workspaces, ws, 'name') or ''  # voc-eval break
 
 
 def set_freeze_attributes(workspaces: Any, freeze_holder: str, values: Mapping[str, str]) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_close_writer.py:141: in test_the_wired_name_read_returns_the_name_or_none
E   AssertionError: assert '' is None
E    +  where '' = <function read_workspace_name at 0xe3cb1c3d0670>(dynamodb.Table(name='voc-workspaces'), 'ws_01M9JFJY8D3C19MRHFEDP65P3K')
E    +    where <function read_workspace_name at 0xe3cb1c3d0670> = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.read_workspace_name
E    +    and   'ws_01M9JFJY8D3C19MRHFEDP65P3K' = new_workspace_id()
FAILED voc-datalake/lambda/shared/test/test_migrate_close_writer.py::test_the_wired_name_read_returns_the_name_or_none
========================= 1 failed, 1 warning in 0.88s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py .           [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py .           [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py .           [100%]
========================= 1 passed, 1 warning in 0.84s =========================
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
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.505.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
