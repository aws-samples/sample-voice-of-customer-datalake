---
item: 7.446.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_the_deployments_keys_are_as_they_were
digest: 52cd52658f41fa6e172a14d16e1c0b49417824ca2457da26f00d8578e6888ea8
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: ec9a1890a73410f660affbd716c5bc69e4248fd2
tree: cb4199ab3404c268806ffe626a5d501fda623411
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B1 of 5 (voc-mp-g's design, voc-lead.md 21:15): the boards' store takes a workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_the_deployments_keys_are_as_they_were
```

## Break

In `voc-datalake/lambda/shared/feature_boards_limits.py`, `return {'pk': scoped_pk(workspace, f'RATE#{board_id}#{poster}#{day}'), 'sk': 'COUNT'}` became `return {'pk': scoped_pk(workspace, f'RATE#{board_id}#{poster}#{day}' + ('' if workspace else '#')), 'sk': 'COUNT'}  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_limits.py b/voc-datalake/lambda/shared/feature_boards_limits.py
index 590024d84..d721c4626 100644
--- a/voc-datalake/lambda/shared/feature_boards_limits.py
+++ b/voc-datalake/lambda/shared/feature_boards_limits.py
@@ -43,7 +43,7 @@ def rate_key(board_id: str, email_lc: str | None, day: str, *,
     """A day's counter of a poster (or the whole board, ``*``) on a board of the scope (``WS#{ws}#`` before it in a
     workspace: its counters are its own)."""
     poster = hashlib.sha256(email_lc.encode()).hexdigest() if email_lc else _BOARD_WIDE
-    return {'pk': scoped_pk(workspace, f'RATE#{board_id}#{poster}#{day}'), 'sk': 'COUNT'}
+    return {'pk': scoped_pk(workspace, f'RATE#{board_id}#{poster}#{day}' + ('' if workspace else '#')), 'sk': 'COUNT'}  # voc-eval3 break
 
 
 def is_limited(board: dict[str, Any], viewer: BoardViewer) -> bool:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__________________ test_the_deployments_keys_are_as_they_were __________________
voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py:63: in test_the_deployments_keys_are_as_they_were
    assert limits.rate_key('brd_1', None, '2026-12-07')['pk'] == 'RATE#brd_1#*#2026-12-07'
E   AssertionError: assert 'RATE#brd_1#*#2026-12-07#' == 'RATE#brd_1#*#2026-12-07'
E     
E     - RATE#brd_1#*#2026-12-07
E     + RATE#brd_1#*#2026-12-07#
E     ?                        +
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_the_deployments_keys_are_as_they_were
============================== 1 failed in 0.40s ===============================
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

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.38s ===============================
```

## Reasons

`test_the_deployments_keys_are_as_they_were`: as its name says. Real path: the boards' stores (shared/feature_boards_store.py, feature_requests_store.py, feature_boards_limits.py) over moto's table and its listing index; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
