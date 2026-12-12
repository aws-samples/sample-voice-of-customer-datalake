---
item: 7.578.00
test: voc-datalake/lambda/engineering/test/test_freeze.py::test_under_the_freeze_defaults_scope_is_refused_too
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_freeze.py::test_under_the_freeze_defaults_scope_is_refused_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 56's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0cee5f603.

## Break

engineering/freeze.py write_refusal: once the scope is default's id the freeze is not asked at all (default's writes go on under M3's freeze)

```diff
diff --git a/voc-datalake/lambda/engineering/freeze.py b/voc-datalake/lambda/engineering/freeze.py
--- a/voc-datalake/lambda/engineering/freeze.py
+++ b/voc-datalake/lambda/engineering/freeze.py
@@ -35,6 +35,8 @@
 def write_refusal(scope: str = ENGINEERING_SCOPE) -> dict[str, Any] | None:
     """The function URL's answer refusing an engineering write now (its status, headers and JSON body), or None to
     go on."""
+    if scope != DEFAULT_ENGINEERING_SCOPE:  # voc-eval break
+        return None
     try:
         refuse_after_the_move(ROUTE_MOVED_EVEN, workspace=None if scope == DEFAULT_ENGINEERING_SCOPE else scope,
                               message=ENGINEERING_MOVED_MESSAGE)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_freeze.py F                    [100%]
voc-datalake/lambda/engineering/test/test_freeze.py:50: in test_under_the_freeze_defaults_scope_is_refused_too
E   AssertionError: assert None == (503, {'success': False, 'error': 'This deployment is moving into its workspace; please try again shortly.', 'code': 'deployment_moving', 'retry_after': 60})
E    +  where None = _body(None)
E    +    where None = write_refusal('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FAILED voc-datalake/lambda/engineering/test/test_freeze.py::test_under_the_freeze_defaults_scope_is_refused_too
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_freeze.py .                    [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_freeze.py .                    [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_freeze.py .                    [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Under the freeze defaults scope is refused too.
- **Real path.** The real engineering board API and broker handlers (lambda/engineering/board/api.py, connectors/handler.py) and freeze.py run over moto's tables, the freeze row and the mark written as M3 writes them; the code host is the network edge's stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (engineering/freeze.py write_refusal: once the scope is default's id the freeze is not asked at all (default's writes go on under M3's freeze)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 56 as 7.578.00 (at 0cee5f603, tree 2dbe9b42), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's 34f520f7f (as 7.599.00, a working number), on this same break, but for the landing-fix test, whose break was drafted here; the Red here is this run's.
