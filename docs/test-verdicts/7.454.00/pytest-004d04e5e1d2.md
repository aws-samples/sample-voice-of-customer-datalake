---
item: 7.454.00
test: voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_ask_naming_a_token_is_deleted_whole_with_it
digest: 0e4c09bc55a22174221daa977b1769548539e7d1341e447f57d1aa6a8540d67e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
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

The asks get their workspace form: an ask, its recipients and their mirrors and its listing are a workspace's own (the daily send counts stay the deployment's: one sending account, one quota), every…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_ask_naming_a_token_is_deleted_whole_with_it
```

## Break

In `voc-datalake/lambda/shared/participants_asks.py`, `release_token(table, row['response_token_hash'], RESPONSE_SK, workspace=workspace)` became `pass  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_asks.py b/voc-datalake/lambda/shared/participants_asks.py
--- a/voc-datalake/lambda/shared/participants_asks.py
+++ b/voc-datalake/lambda/shared/participants_asks.py
@@ -289,7 +289,7 @@
     if workspace is not None:
         for row in rows:
             if isinstance(row.get('response_token_hash'), str):
-                release_token(table, row['response_token_hash'], RESPONSE_SK, workspace=workspace)
+                pass  # voc-eval3 break
         delete_many(table, [*(key for row in rows for key in (
             recipient_key(ask_id, str(row['person_id']), workspace=workspace),
             _mirror_key(ask_id, str(row['person_id']), workspace=workspace))),
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_a_workspace_ask_naming_a_token_is_deleted_whole_with_it _________
voc-datalake/lambda/shared/test/test_participant_asks_workspace.py:180: in test_a_workspace_ask_naming_a_token_is_deleted_whole_with_it
    assert not [key for key in _keys(table) if key[0].startswith(('TOKEN#', ask_partition(ASK_ID, workspace=A)))]
E   AssertionError: assert not [('TOKEN#hhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh', 'RESPONSE')]
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_participant_asks_workspace.py::test_a_workspace_ask_naming_a_token_is_deleted_whole_with_it
============================== 1 failed in 0.52s ===============================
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

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.50s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.50s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_participant_asks_workspace.py .     [100%]

============================== 1 passed in 0.50s ===============================
```

## Reasons

Since 7.480.00 a workspace ask's recipients may hold tokens: its delete releases each one naming the workspace with the ask's rows. Real path: the participants' asks and erasure (shared/participants_asks.py delete_ask and release_token, shared/participants_erasure.py) over moto's voc-participants; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
