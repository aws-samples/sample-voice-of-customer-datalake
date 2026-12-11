---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_a_workspaces_key_is_its_own
digest: b3564680ac999414aef22b908a41cbec7fce82df292aa3ccff591b7a844331d8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_a_workspaces_key_is_its_own
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A workspace's key is put without Overwrite, so a replacement is not stored whole over the old one. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_credentials.py
+++ b/voc-datalake/lambda/shared/workspace_credentials.py
@@ -183,2 +183,2 @@
-    client.put_parameter(Name=name, Value=json.dumps({_EXA_FIELD: key}), Type='SecureString', KeyId=key_id,
-                         Overwrite=True, Tier='Standard')
+    client.put_parameter(Name=name, Value=json.dumps({_EXA_FIELD: key}), Type='SecureString', KeyId=key_id,
+                         Overwrite=False, Tier='Standard')
```

## Red

```
_______________________ test_a_workspaces_key_is_its_own _______________________
<scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py:79: in test_a_workspaces_key_is_its_own
    @given(PARAMETER_PREFIXES, two_workspace_ids(), EXA_KEYS, EXA_KEYS)
                   ^^^
<scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py:88: in test_a_workspaces_key_is_its_own
    assert puts == [{'Name': name, 'Value': json.dumps({'api_key': key}), 'Type': 'SecureString', 'KeyId': KEY_ID,
E   assert [{'Name': '/0...spaces', ...}] == [{'Name': '/0...spaces', ...}]
E     
E     At index 0 diff: {'Name': '/0/ws_00000000000000000000000000/credentials/_radar_exa', 'Value': '{"api_key": "00000000"}', 'Type': 'SecureString', 'KeyId': 'alias/voc-workspaces', 'Overwrite': False, 'Tier': 'Standard'} != {'Name': '/0/ws_00000000000000000000000000/credentials/_radar_exa', 'Value': '{"api_key": "00000000"}', 'Type': 'SecureString', 'KeyId': 'alias/voc-workspaces', 'Overwrite': True, 'Tier': 'Standard'}
E     Use -v to get more diff
E   Falsifying example: test_a_workspaces_key_is_its_own(
E       # The test always failed when commented parts were varied together.
E       prefix='/0',  # or any other generated value
E       pair=('ws_00000000000000000000000000',
E        'ws_01000000000000000000000000'),  # or any other generated value
E       first='00000000',  # or any other generated value
E       second='00000000',  # or any other generated value
E   )
E   
E   You can reproduce this example by temporarily adding @reproduce_failure('6.135.0', b'AXicY2w0YHBkmGmACzA4sjgydsB4cAYALQgK1A==') as a decorator on your test case
FAILED <scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_a_workspaces_key_is_its_own
============================== 1 failed in 4.22s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_a_workspaces_key_is_its_own
============================== 1 passed in 0.73s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.77s ===============================
```

## Reasons

- **tests_item**: Each save is one SecureString put under the workspace's own name, overwritten, standard tier.
- **real_path**: the item's own production code (`lambda/shared/workspace_credentials.py`), driven by `lambda/shared/test/test_workspace_radar_exa_key.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
