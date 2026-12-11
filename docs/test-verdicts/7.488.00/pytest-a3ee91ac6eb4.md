---
item: 7.488.00
test: voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_malformed_key_is_a_400_and_nothing_is_written[body0]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_malformed_key_is_a_400_and_nothing_is_written[body0]'
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The key rule takes 5 characters, so a short key is stored.

```diff
diff --git a/voc-datalake/lambda/shared/radar_exa_key.py b/voc-datalake/lambda/shared/radar_exa_key.py
--- a/voc-datalake/lambda/shared/radar_exa_key.py
+++ b/voc-datalake/lambda/shared/radar_exa_key.py
@@ -34,7 +34,7 @@
 __all__ = ['delete_exa_key', 'exa_key_configured', 'load_exa_key', 'load_workspace_exa_key', 'put_exa_key',
            'validate_exa_key']
 
-_KEY_RE: Final = re.compile(r'[A-Za-z0-9_-]{8,200}')
+_KEY_RE: Final = re.compile(r'[A-Za-z0-9_-]{5,200}')
 _NOT_FOUND: Final = 'ParameterNotFound'
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py F           [100%]
voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py:154: in test_a_malformed_key_is_a_400_and_nothing_is_written
E   AssertionError: assert (200, {'Name'...': 'admin'}}]) == (400, None, [])
E     
E     At index 0 diff: 200 != 400
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_malformed_key_is_a_400_and_nothing_is_written[body0]
========================= 1 failed, 1 warning in 1.18s =========================
```

## Green

After `radar_exa_key.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py .           [100%]
========================= 1 passed, 1 warning in 1.16s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py .           [100%]
========================= 1 passed, 1 warning in 1.16s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py .           [100%]
========================= 1 passed, 1 warning in 1.16s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: PUT {'api_key': 'short'} is a 400 with nothing stored or audited.
- **real_path**: the item's own production code (`lambda/shared/radar_exa_key.py`), driven by `lambda/api/test/test_radar_exa_key_workspace.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.488.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
