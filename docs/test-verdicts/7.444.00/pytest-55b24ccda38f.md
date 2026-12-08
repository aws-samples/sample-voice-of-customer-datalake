---
item: 7.444.00
test: voc-datalake/lambda/shared/test/test_migration_routes_forms.py::test_each_routable_form_gets_its_lookup_naming_default_and_routes_there
digest: bb87de1911e0b3792e205c57b01de235b39d886a207479baf52c879b0a73e9b0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_forms.py::test_each_routable_form_gets_its_lookup_naming_default_and_routes_there
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Every form is taken for one the public routes never route. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -459,1 +459,1 @@
-        if not ROUTABLE_FORM_ID.fullmatch(form):
+        if True:
```

## Red

```
___ test_each_routable_form_gets_its_lookup_naming_default_and_routes_there ____
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_forms.py:76: in test_each_routable_form_gets_its_lookup_naming_default_and_routes_there
    assert (report.get('status'), report.get('routed'), report.get('already')) == ('ready', 2, 0), report
E   AssertionError: {'route': 'forms', 'status': 'ready', 'outcome': 'routed', 'read': 5, ...}
E   assert ('ready', 0, 0) == ('ready', 2, 0)
E     
E     At index 1 diff: 0 != 2
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_forms.py::test_each_routable_form_gets_its_lookup_naming_default_and_routes_there
============================== 1 failed in 1.09s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_forms.py::test_each_routable_form_gets_its_lookup_naming_default_and_routes_there
============================== 1 passed in 1.48s ===============================
```

```
============================== 1 passed in 1.14s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

## Reasons

- **tests_item**: each routable form gets one lookup naming default (its time the run's), so a public submission to it reaches default; a form with no lookup stays the deployment's.
- **real_path**: the route's own `route_forms` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-aggregates (default's copied forms) and voc-workspaces (their lookups); its clock the test's.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
