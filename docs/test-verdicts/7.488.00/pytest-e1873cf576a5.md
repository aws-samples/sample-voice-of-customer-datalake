---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_a_malformed_workspace_id_or_prefix_is_refused_before_any_call
digest: b3564680ac999414aef22b908a41cbec7fce82df292aa3ccff591b7a844331d8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_a_malformed_workspace_id_or_prefix_is_refused_before_any_call
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The save builds the key's name by hand, so a malformed id or prefix is never refused.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_credentials.py b/voc-datalake/lambda/shared/workspace_credentials.py
--- a/voc-datalake/lambda/shared/workspace_credentials.py
+++ b/voc-datalake/lambda/shared/workspace_credentials.py
@@ -179,7 +179,7 @@
     """Store (or replace) workspace ``ws``'s Radar Exa key (already checked by shared/radar_exa_key.py
     ``validate_exa_key``): a SecureString under ``key_id`` (the deployment's customer-managed key), standard tier,
     overwritten whole. The name is built first, so a bad prefix or id is a ``ValueError`` before any call."""
-    name = radar_exa_parameter_name(prefix, ws)
+    name = f'{prefix}/{ws}/credentials/_radar_exa'
     client.put_parameter(Name=name, Value=json.dumps({_EXA_FIELD: key}), Type='SecureString', KeyId=key_id,
                          Overwrite=True, Tier='Standard')
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py F        [100%]
voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py:166: in test_a_malformed_workspace_id_or_prefix_is_refused_before_any_call
E   Failed: DID NOT RAISE ValueError
FAILED voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_a_malformed_workspace_id_or_prefix_is_refused_before_any_call
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `workspace_credentials.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py .        [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py .        [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py .        [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: A malformed workspace id or prefix is a ValueError before any SSM call.
- **real_path**: the item's own production code (`lambda/shared/workspace_credentials.py`), driven by `lambda/shared/test/test_workspace_radar_exa_key.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.488.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
