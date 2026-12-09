---
item: 7.488.00
test: voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_malformed_key_is_a_400_and_nothing_is_written[body0]
digest: e2833576d2e12aad17b17fed091654d14ae7976931259e92c75cf9ed1af0dcdd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 07e3d7e4e
tree: dac327d677bc536736b42a70f0c6da6edd83d7b7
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

The key rule takes 5 characters, so a short key is stored. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/radar_exa_key.py
+++ b/voc-datalake/lambda/shared/radar_exa_key.py
@@ -37,1 +37,1 @@
-_KEY_RE: Final = re.compile(r'[A-Za-z0-9_-]{8,200}')
+_KEY_RE: Final = re.compile(r'[A-Za-z0-9_-]{5,200}')
```

## Red

```
_________ test_a_malformed_key_is_a_400_and_nothing_is_written[body0] __________
<scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py:154: in test_a_malformed_key_is_a_400_and_nothing_is_written
    assert (status, _stored(), _audit()) == (400, None, [])
E   AssertionError: assert (200, {'Name'...': 'admin'}}]) == (400, None, [])
E     
E     At index 0 diff: 200 != 400
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_malformed_key_is_a_400_and_nothing_is_written[body0]
============================== 1 failed in 1.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_radar_exa_key_workspace.py::test_a_malformed_key_is_a_400_and_nothing_is_written[body0]
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 1.14s ===============================
```

```
============================== 1 passed in 1.33s ===============================
```

## Reasons

- **tests_item**: PUT {'api_key': 'short'} is a 400 with nothing stored or audited.
- **real_path**: the item's own production code (`lambda/shared/radar_exa_key.py`), driven by `lambda/api/test/test_radar_exa_key_workspace.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
