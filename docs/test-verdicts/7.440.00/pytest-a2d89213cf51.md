---
item: 7.440.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_the_families_the_copy_steps_gained_are_judged_by_their_place[radar-review]
digest: 992d36b67e7f0756dd055441e8add9905d11bf1dbc22e5a9c01a048d18e5e67d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-lead/author
sha: a38210c7d
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_the_families_the_copy_steps_gained_are_judged_by_their_place[radar-review]'
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The Radar's reviews are taken for a family whose copies are to be deleted.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2623,7 +2623,7 @@
     'agents': GONE_DELETE, 'agent_runs': GONE_DELETE,
     'feedback': GONE_STOP,
     # the Radar's rows (7.427.00, 7.435.00): kept, as the design keeps them; only voc-retention removes them
-    'radar': GONE_STOP, RADAR_REVIEWS: GONE_STOP,
+    'radar': GONE_STOP, RADAR_REVIEWS: GONE_DELETE,
 }
 #: The families a copy step copies that no policy names yet, on purpose (voc-lead.md, voc-mp-h's 00:08 shape: the
 #: lead's call): a gone source in one is refused ``delta_gone_unplaced``. Every copied family is in exactly one of the
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:160: in test_the_families_the_copy_steps_gained_are_judged_by_their_place
E   AssertionError: {'status': 'refused', 'step': 'delta-gone', 'applied': True, 'checked_at': '2026-12-08T12:00:00.817205+00:00', ...}
E   assert ('refused', '..._reviews': 1}) == ('refused', '..._reviews': 1})
E     
E     At index 1 diff: 'delta_not_built' != 'delta_source_gone'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_the_families_the_copy_steps_gained_are_judged_by_their_place[radar-review]
========================= 1 failed, 1 warning in 0.92s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a Radar review gone since M2 refuses M3 as `delta_source_gone` (kept, as the design keeps the Radar's rows), counted under `radar_reviews`.
- **real_path**: the migration copy's own `delta-gone` step (`scripts/workspaces/migrate_copy.py` `delta_gone_step`, through the script's own wiring and `store_for` on moto) in a delta pass, over default's copies and their sources.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.440.00, for its own evaluator, whose session has finished (voc-lead's ask): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
