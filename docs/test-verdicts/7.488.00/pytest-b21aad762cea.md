---
item: 7.488.00
test: voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_an_aws_refusal_is_a_500_that_never_carries_the_key[PUT-body0-The Exa key could not be saved-save]
digest: f40c9d48e0ee448e456fbcb7058d14e4fc78440f93170f21bbc124aaf0072e5d
verdict: ACCEPT
evaluator: voc-eval/248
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_an_aws_refusal_is_a_500_that_never_carries_the_key[PUT-body0-The Exa key could not be saved-save]'
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The asked change is audited only after it succeeds, so a refused save leaves only the failure row.

```diff
diff --git a/voc-datalake/lambda/shared/radar_exa_routes.py b/voc-datalake/lambda/shared/radar_exa_routes.py
--- a/voc-datalake/lambda/shared/radar_exa_routes.py
+++ b/voc-datalake/lambda/shared/radar_exa_routes.py
@@ -125,9 +125,9 @@
         radar_exa_parameter_name(prefix, workspace.ws)
     except ValueError as error:
         raise ConfigurationError('Workspace parameters not configured') from error
-    _record(workspace, action)
     try:
         change(get_ssm_client(), prefix)
+        _record(workspace, action)
     except (ClientError, BotoCoreError) as error:
         logger.warning("Radar: a workspace's Exa key could not be changed", extra={'error_type': type(error).__name__})
         _record_failure(workspace, action)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py F           [100%]
voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py:183: in test_an_aws_refusal_is_a_500_that_never_carries_the_key
E   AssertionError: assert [('save', True)] == [('save', Fal...'save', True)]
E     
E     At index 0 diff: ('save', True) != ('save', False)
E     Right contains one more item: ('save', True)
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_an_aws_refusal_is_a_500_that_never_carries_the_key[PUT-body0-The Exa key could not be saved-save]
========================= 1 failed, 1 warning in 0.90s =========================
```

## Green

After `radar_exa_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py .           [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py .           [100%]
========================= 1 passed, 1 warning in 1.22s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py .           [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: An SSM refusal is a 500 'could not be saved', no key leaked, audit rows (save, False) then (save, True).
- **real_path**: the item's own production code (`lambda/shared/radar_exa_routes.py`), driven by `lambda/api/test/test_radar_exa_key_workspace.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.488.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
