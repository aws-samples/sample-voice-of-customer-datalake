---
item: 7.460.00
test: voc-datalake/lambda/shared/test/test_migration_mark.py::test_while_default_is_migrating_the_mark_is_never_read
digest: 8a0ebaa6176ae4ad9ef5032aa8e9230c6ea01c9022be3981ecd8b12bf595f915
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 698db5706011bbda3d798443396de5e31dc25818
tree: 25b4f4f77d93f4c95c05143483be2f1e07a8f1c7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3-4, the routes, R1: the deployment's API tokens and MCP grants are routed to default after M3's mark.
- `migration_routes.route_tokens`: each `MCPGTOKEN` / `TOKEN#{id}` row whose `workspace` is absent or null gets
  default's id by a conditional write (the row exists, its `workspace` still absent or null); one of another workspace,
  or holding a value that names none, is left as it is (`elsewhere`). Only the routing fields are read, never a
  secret's hash. A dry run writes nothing; a rerun routes nothing twice.
- The serving record: one page (a fixed count of rows) a record in `WS#{d}` / `MIGRATION#serving#tokens#{page}`, the
  migration key's HMAC of each serving row's routing fields only, and a closing `#end` record (its pages, `done`).
- It stops by name: the run's guard before each page (no write before it), a row changed between its read and its
  write, more pages than the cap; what a stopped page routed is recorded, the closing record left not done.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark.py::test_while_default_is_migrating_the_mark_is_never_read
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

(Refitted to the code as it is now, the same rule: 7.483.00 rewrote migrating_default (the guard read once, the freeze first, the mark through marks_the_default); the same rule broken there.) A migrating default is judged by the mark too. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
index 5d9bb856e..d4ace73f5 100644
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -232,8 +232,6 @@ def migrating_default(table: Any) -> str | None:
     holder, status = _default_holder(table)
     if holder is None:
         return None   # no default at all: one read, as before the mark existed
-    if status == MIGRATING:
-        return holder
     # under the freeze only, and strictly: a faulty mark raises (fails closed), never reaches nothing
     if not deployment_frozen(table):
         return None
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____________ test_while_default_is_migrating_the_mark_is_never_read ____________
voc-datalake/lambda/shared/test/test_migration_mark.py:109: in test_while_default_is_migrating_the_mark_is_never_read
    assert migrating_default(Counting()) == ws
E   AssertionError: assert None == 'ws_01M9DASFWC5DW7R71E7KJCX5GA'
E    +  where None = migrating_default(<shared.test.test_migration_mark.test_while_default_is_migrating_the_mark_is_never_read.<locals>.Counting object at 0xed6237162e40>)
E    +    where <shared.test.test_migration_mark.test_while_default_is_migrating_the_mark_is_never_read.<locals>.Counting object at 0xed6237162e40> = <class 'shared.test.test_migration_mark.test_while_default_is_migrating_the_mark_is_never_read.<locals>.Counting'>()
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,400+0000","service":"test-shared","workspace_id":"ws_01M9DASFWC5DW7R71E7KJCX5GA"}
------------------------------ Captured log call -------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_mark.py::test_while_default_is_migrating_the_mark_is_never_read
============================== 1 failed in 0.50s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark.py .                 [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark.py .                 [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_mark.py .                 [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

- **tests_item**: while default is migrating it is the migration's, and the mark is never read.
- **real_path**: the shared `migrating_default` and `marked_workspace` (`lambda/shared/platform_workspaces.py`, `migration_mark.py`) over moto's voc-workspaces holding the default slug, its META, the mark and the freeze row (or a stand-in recording each read).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7), taken for voc-eval2 (voc-lead's 23:38 split): the entry moved with 7.483.00's edits to test_migration_mark.py The Break above is the recorded one, replayed; the Red and Green above are this run's.
