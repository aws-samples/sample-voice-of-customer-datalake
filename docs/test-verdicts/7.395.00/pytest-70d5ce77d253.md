---
item: 7.395.00
test: voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_the_harness_regexes_take_the_workspaces_keys_only
digest: fa83f463fdd61a885bc19b26c3f3755d694aba85cf3cf80ce066aa35071e7f15
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

The engineering agents per workspace, 3g3-c Option A, part 1: the scope switch.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_the_harness_regexes_take_the_workspaces_keys_only
```

## Break

the harness's run keys (`gate_tools._RUNS`) match any workspace's, not the scope's only. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py b/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
index 6d8545330..1b1dd79a5 100644
--- a/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
@@ -45,7 +45,7 @@ MAX_SHARDS: Final = 40
 MAX_FINDINGS: Final = 200
 MAX_SHARD_BYTES: Final = 2 * 1024 * 1024
 #: The run workspace's keys in the engineering scope (connectors/identity.py WORKSPACE), escaped.
-_RUNS: Final = 'ws/' + re.escape(WORKSPACE) + '/runs/'
+_RUNS: Final = 'ws/' + '[^/]+' + '/runs/'  # voc-eval3 break
 _RECORD_KEY: Final = re.compile(_RUNS + r'(?P<run>[A-Za-z0-9_-]{1,64})/gate-runner-[0-9]{1,3}/commits/'
                                 r'(?P<commit>[0-9a-f]{40}|[0-9a-f]{64})/_gate/attempt-[1-9][0-9]{0,3}/record\.json\Z')
 _SHARD_KEY: Final = re.compile(_RUNS + r'(?P<run>[A-Za-z0-9_-]{1,64})/(?P<agent>(?:hunter|commit-reviewer|'
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___ test_with_the_variable_the_harness_regexes_take_the_workspaces_keys_only ___
voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py:182: in test_with_the_variable_the_harness_regexes_take_the_workspaces_keys_only
    assert found == [(True, False)] * 3
E   assert [(True, True)...(True, False)] == [(True, False...(True, False)]
E     
E     At index 0 diff: (True, True) != (True, False)
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_the_harness_regexes_take_the_workspaces_keys_only
============================== 1 failed in 0.51s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py . [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py . [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py . [100%]

============================== 1 passed in 0.47s ===============================
```

## Reasons

Set, the harness's gate-record, shard and submitted-patch key patterns accept the workspace's keys and refuse `default`'s: an agent never reads or submits under the other scope. Red on this break at its own assertion. Real path: the modules as they import the one read (shared/engineering_scope.py), reloaded with the variable set or unset; nothing of the rule under test mocked. Not a tautology: the expected names are the test's literals (`default`'s, and a made-up workspace id's), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind a setting no deployment sets yet (`ENGINEERING_WORKSPACE`, `-c engineeringWorkspace`): pre-judged on c23d2ef3c with 12 breaks (voc-eval3's 16:35 line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 19's frozen sha (c9289346d): the entry moved with 7.418.01's or 7.419.00's edits to its test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 23's frozen sha (05fd5383d): the entry moved with 7.424.00's edits to the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
