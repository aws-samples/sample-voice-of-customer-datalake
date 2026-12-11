---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_a_deployment_key_the_route_would_refuse_stops_the_step_and_dry_run
digest: 15ec0012d7132a9bd1050450868b0d6b5246ec3c938ffc3a13ef62c83a339b76
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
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

A workspace's own Radar Exa key (the owner's decision of 2026-12-08, option B, with A as the stopgap): each
workspace's admins store and remove its own key, only its scans use it, and the migration copies the deployment's key
into `default`'s. Before this release a workspace kept no key (its key routes answered 409) and its scans never used
Exa.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_a_deployment_key_the_route_would_refuse_stops_the_step_and_dry_run
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A deployment key the route would refuse is read as no key, and the step goes on. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1423,2 +1423,2 @@
-    except ValueError:
-        return report(m1.REFUSED, reason=RADAR_EXA_REFUSED, workspace_id=found)
+    except ValueError:
+        key = None
```

## Red

```
___ test_a_deployment_key_the_route_would_refuse_stops_the_step_and_dry_run ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py:180: in test_a_deployment_key_the_route_would_refuse_stops_the_step_and_dry_run
    assert (report.get('status'), report.get('reason')) == ('refused', 'radar_exa_refused')
E   AssertionError: assert ('ready', None) == ('refused', '..._exa_refused')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_a_deployment_key_the_route_would_refuse_stops_the_step_and_dry_run
============================== 1 failed in 1.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_a_deployment_key_the_route_would_refuse_stops_the_step_and_dry_run
============================== 1 passed in 1.20s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 1.18s ===============================
```

## Reasons

- **tests_item**: A malformed deployment key refuses the step and its dry run (radar_exa_refused), nothing written.
- **real_path**: the item's own production code (`scripts/workspaces/migrate_copy.py`), driven by `lambda/shared/test/test_migrate_copy_radar_exa.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
