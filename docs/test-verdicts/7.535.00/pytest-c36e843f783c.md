---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_the_rekeyed_support_keeps_its_values_without_the_person
digest: d44e8cc652408f1c89cb72de356187165c83aca5650cb8b9953d6152b4bf6850
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' migration follow-up (on 7.520.00): a supporter erased between M2 and M3 counts once in default, and the audience rebuild no longer refuses into…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_the_rekeyed_support_keeps_its_values_without_the_person
```

## Break

In `voc-datalake/lambda/jobs/retention/boards_rekey.py`, `_DROPPED: Final = frozenset({'email', 'name', 'pk', 'sk', 'support_id', MIGRATED_FROM})` became `_DROPPED: Final = frozenset({'name', 'pk', 'sk', 'support_id', MIGRATED_FROM})  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards_rekey.py b/voc-datalake/lambda/jobs/retention/boards_rekey.py
--- a/voc-datalake/lambda/jobs/retention/boards_rekey.py
+++ b/voc-datalake/lambda/jobs/retention/boards_rekey.py
@@ -57,7 +57,7 @@
 # What the re-keyed row drops: the person, and the old key / id it is replaced under. A copy's ``migrated_from``,
 # which names the old, email-derived key (``SUP#{sha256(request, email)}``), is not kept as read: it is rewritten to
 # the new key (``_copy_marker``); its time stays (the module docstring says why: migration_copy.py ``_ours``).
-_DROPPED: Final = frozenset({'email', 'name', 'pk', 'sk', 'support_id', MIGRATED_FROM})
+_DROPPED: Final = frozenset({'name', 'pk', 'sk', 'support_id', MIGRATED_FROM})  # voc-eval3 break
 
 
 def _copy_marker(row: Mapping[str, Any], request_id: str, support_id: str) -> dict[str, Any]:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_________ test_the_rekeyed_support_keeps_its_values_without_the_person _________
voc-datalake/lambda/jobs/retention/test/test_board_rekey.py:58: in test_the_rekeyed_support_keeps_its_values_without_the_person
    assert 'email' not in row
E   AssertionError: assert 'email' not in {'request_id': 'fr_000000000001', 'email': 'account.manager@example.com', 'is_reporter': True, 'customer': 'Example Air', ...}

FAILED voc-datalake/lambda/jobs/retention/test/test_board_rekey.py::test_the_rekeyed_support_keeps_its_values_without_the_person
======================= 11 failed, 206 passed in 34.66s ========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_rekey.py .            [100%]

============================== 1 passed in 0.36s ===============================
```

## Reasons

`test_the_rekeyed_support_keeps_its_values_without_the_person`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (11 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
