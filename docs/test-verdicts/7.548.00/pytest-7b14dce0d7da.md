---
item: 7.548.00
test: voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py::test_a_restart_between_unlimited_and_the_boards_keeps_the_id[unlimited failed, boards asked]
digest: d18f947262c4774fedf6c1942bdddf2c801e011834f90fff19a26c0b8f2f5275
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.544.00's follow-up (its review's F1).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py::test_a_restart_between_unlimited_and_the_boards_keeps_the_id[unlimited failed, boards asked]'
```

## Break

(Refitted to the code as it is now, the same rule: a restart's source read as named, an erasure that reaches the boards never as unlimited.) 7.548.00's fix reverted: its own change to `voc-datalake/lambda/api/settings_handler.py` (commit 3fe4e1720) applied in reverse, so a restart that switches between an unlimited erasure by email and one limited to the boards' own source gets a new id. In my scratch tree at train 44's freeze (3fe4e1720, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2884,7 +2884,7 @@
     boards (shared/feature_requests_raw.py ``erasure_reaches_boards``, the worker's rule too) reads as unlimited, since
     any such erasure re-keys the boards' +1s and so must share their secret."""
     named = source if isinstance(source, str) and source else None
-    return None if erasure_reaches_boards(field, named) else named
+    return named  # voc-eval3 break
 
 
 def _restart_hash(field: str, value: str) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py F          [100%]
voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py:37: in test_a_restart_between_unlimited_and_the_boards_keeps_the_id
E   AssertionError: assert 'er_01a28905fc4b' == 'er_000000000000'
E     
E     - er_000000000000
E     + er_01a28905fc4b
FAILED voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py::test_a_restart_between_unlimited_and_the_boards_keeps_the_id[unlimited failed, boards asked]
========================= 1 failed, 1 warning in 0.68s =========================
```

## Green

After `settings_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py .          [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py .          [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_erasure_stable_id_boards.py .          [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

## Reasons

`test_a_restart_between_unlimited_and_the_boards_keeps_the_id`: as its name says. This case: `unlimited failed, boards asked`. Real path: the erasure route (api/settings_handler.py _continued_erasure) through POST /settings/erasure over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as the fix it proposes, here at the freeze (no pre-judge): red with its own change reverted.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19), for its own evaluator, voc-eval3: train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
