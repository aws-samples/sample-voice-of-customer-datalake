---
item: 7.466.01
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_a_copy_steps_page_names_an_archived_object_as_the_object_walks_do
digest: 82a8779b269aec5a7251bbf42e138875ec93d21bc306d16b0b9abef9fd7850c1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_a_copy_steps_page_names_an_archived_object_as_the_object_walks_do
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A copy step's page names an archived object by its parent refusal, uncounted. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3034,7 +3034,7 @@
     if isinstance(stopped, m1.PageCapReached):  # a registry past --max-pages (P1): never judged on part of it
         return {'reason': PAGE_CAP}
     if isinstance(stopped, objects.ObjectArchived):  # a row's or a feedback item's object refused as archived
-        return _object_stop(stopped)
+        return {'reason': OBJECT_REFUSED, 'family': stopped.family}
     if isinstance(stopped, REFUSALS):
         return _refusal_fields(stopped)
     reasons = {copier.FamilyDiffers: FAMILY_DIFFERS, copier.ItemNamesWorkspace: ITEM_NAMES_WORKSPACE,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:289: in test_a_copy_steps_page_names_an_archived_object_as_the_object_walks_do
E   AssertionError: assert {'reason': 'o...': 'projects'} == {'reason': 'o..._archived': 1}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'reason': 'object_refused'} != {'reason': 'object_archived'}
E     Right contains 1 more item:
E     {'projects_archived': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_a_copy_steps_page_names_an_archived_object_as_the_object_walks_do
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a copy step's page names an archived row object as the object walks do.
- **real_path**: the migration copy's own steps (`scripts/workspaces/migrate_copy.py`, `migration_objects.py`) over moto's S3, an S3 stand-in where the test makes a GET answer `InvalidObjectState` or another error.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged), taken for voc-eval2 (voc-lead's 12:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
