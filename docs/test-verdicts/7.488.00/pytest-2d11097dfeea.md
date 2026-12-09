---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_a_malformed_value_is_refused_by_name[exa-key-0123]
digest: a6adc49087de5415883ecb0394cee1917de084280101ab3c0d46277e097564b1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_a_malformed_value_is_refused_by_name[exa-key-0123]'
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A stored value that is not JSON is taken as the key itself (a bare legacy value is sent to Exa). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_credentials.py
+++ b/voc-datalake/lambda/shared/workspace_credentials.py
@@ -150,2 +150,2 @@
-    except MalformedCredentials:
-        key = None
+    except MalformedCredentials:
+        key = raw
```

## Red

```
___________ test_a_malformed_value_is_refused_by_name[exa-key-0123] ____________
<scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py:125: in test_a_malformed_value_is_refused_by_name
    with pytest.raises(MalformedCredentials, match=exactly('the Radar Exa key parameter is not {"api_key": text}')):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE MalformedCredentials
FAILED <scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_a_malformed_value_is_refused_by_name[exa-key-0123]
============================== 1 failed in 0.62s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_a_malformed_value_is_refused_by_name[exa-key-0123]
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **tests_item**: A stored 'exa-key-0123' (not {"api_key": text}) raises MalformedCredentials by its message.
- **real_path**: the item's own production code (`lambda/shared/workspace_credentials.py`), driven by `lambda/shared/test/test_workspace_radar_exa_key.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
