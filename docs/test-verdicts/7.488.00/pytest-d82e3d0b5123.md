---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_the_key_is_beside_the_plugins_and_never_one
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_the_key_is_beside_the_plugins_and_never_one
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The key's last name segment loses its leading underscore, so it is a valid plugin id. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_ids.py
+++ b/voc-datalake/lambda/shared/workspace_ids.py
@@ -131,1 +131,1 @@
-RADAR_EXA_NAME: Final = '_radar_exa'
+RADAR_EXA_NAME: Final = 'radar_exa'
```

## Red

```
_______________ test_the_key_is_beside_the_plugins_and_never_one _______________
<scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py:144: in test_the_key_is_beside_the_plugins_and_never_one
    @given(PARAMETER_PREFIXES, PLUGIN_IDS)
                   ^^^
<scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py:147: in test_the_key_is_beside_the_plugins_and_never_one
    assert name == f'{credentials_path(prefix, WS)}/_radar_exa'
E   AssertionError: assert '/0/ws_01JC3Q...als/radar_exa' == '/0/ws_01JC3Q...ls/_radar_exa'
E     
E     Skipping 35 identical leading characters in diff, use -v to show
E     - edentials/_radar_exa
E     ?           -
E     + edentials/radar_exa
E   Falsifying example: test_the_key_is_beside_the_plugins_and_never_one(
E       # The test always failed when commented parts were varied together.
E       prefix='/0',  # or any other generated value
E       plugin='0',  # or any other generated value
E   )
E   
E   You can reproduce this example by temporarily adding @reproduce_failure('6.135.0', b'AAGBMABBAIEwQQA=') as a decorator on your test case
FAILED <scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_the_key_is_beside_the_plugins_and_never_one
============================== 1 failed in 2.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_workspace_radar_exa_key.py::test_the_key_is_beside_the_plugins_and_never_one
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

## Reasons

- **tests_item**: The key's name is {credentials path}/_radar_exa, not a plugin id and not a plugin's name.
- **real_path**: the item's own production code (`lambda/shared/workspace_ids.py`), driven by `lambda/shared/test/test_workspace_radar_exa_key.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
