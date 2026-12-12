---
item: 7.578.00
test: voc-datalake/lambda/engineering/test/test_freeze.py::test_each_broker_write_is_refused_under_the_freeze_and_nothing_reaches_the_host[push_bundle]
digest: 65a141f8dbbc2cdc15ae743c00331ef7e24fc74e808488d9096e82aad5869e47
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 0cee5f603
tree: 2dbe9b42f5ba5ab2a27cd0eecf40c5d7b059cf1b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 2a: the engineering agents' writes are refused under M3's freeze, and M1 counts a live engineering run as busy (docs/multi-workspace.md, the cut-over mark's preconditions). Nothing changes before a freeze row or a mark exists, and only M3's script, its `run --apply` still refused, writes one.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/test/test_freeze.py::test_each_broker_write_is_refused_under_the_freeze_and_nothing_reaches_the_host[push_bundle]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 56's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0cee5f603.

## Break

engineering/connectors/handler.py _answer: push_bundle skips the freeze check and reaches the code host

```diff
diff --git a/voc-datalake/lambda/engineering/connectors/handler.py b/voc-datalake/lambda/engineering/connectors/handler.py
--- a/voc-datalake/lambda/engineering/connectors/handler.py
+++ b/voc-datalake/lambda/engineering/connectors/handler.py
@@ -373,7 +373,7 @@
     operation: str | None = None
     try:
         operation, args = _request(event)
-        if operation in WRITING_OPERATIONS and (refused := write_refusal()) is not None:
+        if operation in WRITING_OPERATIONS and operation != PUSH_BUNDLE and (refused := write_refusal()) is not None:  # voc-eval break
             return operation, refused   # M3's freeze, or the move before the scope is default's
         return operation, _response(200, {'result': _OPERATIONS[operation](broker, caller, args)})
     except BadRequest as exc:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_freeze.py F                    [100%]
voc-datalake/lambda/engineering/test/test_freeze.py:125: in test_each_broker_write_is_refused_under_the_freeze_and_nothing_reaches_the_host
E   AssertionError: assert ('push_bundle...y attempt).'}) == ('push_bundle...y_after': 60})
E     
E     At index 1 diff: 400 != 503
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/test/test_freeze.py::test_each_broker_write_is_refused_under_the_freeze_and_nothing_reaches_the_host[push_bundle]
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_freeze.py .                    [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_freeze.py .                    [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_freeze.py .                    [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each broker write is refused under the freeze and nothing reaches the host.
- **Real path.** The real engineering board API and broker handlers (lambda/engineering/board/api.py, connectors/handler.py) and freeze.py run over moto's tables, the freeze row and the mark written as M3 writes them; the code host is the network edge's stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (engineering/connectors/handler.py _answer: push_bundle skips the freeze check and reaches the code host), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 56 as 7.578.00 (at 0cee5f603, tree 2dbe9b42), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's 34f520f7f (as 7.599.00, a working number), on this same break, but for the landing-fix test, whose break was drafted here; the Red here is this run's.
