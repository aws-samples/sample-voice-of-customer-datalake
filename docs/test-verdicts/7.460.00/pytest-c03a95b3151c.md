---
item: 7.460.00
test: voc-datalake/lambda/shared/test/test_migration_mark.py::test_while_default_is_migrating_the_mark_is_never_read
digest: 2265f19527976df8b0bd85bd778edaebedbe7e03db8a60f70a8a35655fac2677
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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

(Refitted to the code as it is now, the same rule: 7.483.00 rewrote migrating_default (the guard read once, the freeze first, the mark through marks_the_default); the same rule broken there.) A migrating default is judged by the mark too. In the scratch tree:.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -248,8 +248,6 @@
             raise FaultyGuard('the slug guard names no workspace under the cut-over freeze')
         return None
     status = _status(table, holder)
-    if status == MIGRATING:
-        return holder
     # under the freeze only, and strictly: a faulty mark raises (fails closed), never reaches nothing
     if not deployment_frozen(table):
         return None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark.py F                 [100%]
voc-datalake/lambda/shared/test/test_migration_mark.py:109: in test_while_default_is_migrating_the_mark_is_never_read
E   AssertionError: assert None == 'ws_01MA72RP0CAFZ47P7EF7D869Y2'
E    +  where None = migrating_default(<shared.test.test_migration_mark.test_while_default_is_migrating_the_mark_is_never_read.<locals>.Counting object at 0xea4da6e54590>)
E    +    where <shared.test.test_migration_mark.test_while_default_is_migrating_the_mark_is_never_read.<locals>.Counting object at 0xea4da6e54590> = <class 'shared.test.test_migration_mark.test_while_default_is_migrating_the_mark_is_never_read.<locals>.Counting'>()
FAILED voc-datalake/lambda/shared/test/test_migration_mark.py::test_while_default_is_migrating_the_mark_is_never_read
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `platform_workspaces.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark.py .                 [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark.py .                 [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark.py .                 [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

## Reasons

- **tests_item**: while default is migrating it is the migration's, and the mark is never read.
- **real_path**: the shared `migrating_default` and `marked_workspace` (`lambda/shared/platform_workspaces.py`, `migration_mark.py`) over moto's voc-workspaces holding the default slug, its META, the mark and the freeze row (or a stand-in recording each read).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7), taken for voc-eval2 (voc-lead's 23:38 split): the entry moved with 7.483.00's edits to test_migration_mark.py The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
