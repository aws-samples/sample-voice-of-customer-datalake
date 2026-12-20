---
item: 7.590.00
test: voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py::TestOnceTheScopeIsDefaultsId::test_under_the_freeze_defaults_header_is_refused_too
digest: dfd0572b753845739eea2f53f0313af0e3532e011bf9f98f77bc1e63e54385d7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: a4c747b4d
tree: 8411108793cc568efc9a126b3a6130e0ff5d6ec7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 3: the engineering agents in default after the move (docs/multi-workspace.md, 3g3-c; the route split's "until 3g3-c"). Nothing changes while the engineering scope is the literal `default` but three things that were wrong already: an engineering call from the web app or MCP inside a workspace no longer sends that workspace's header (with the projects seam on it answered 409 `not_per_workspace_yet`), M2's `agents` step copies the engineering agents and flows instead of refusing them, and a token minted in a workspace is no longer offered the engineering tools. Once M3's step 7 deploy makes the scope default's id (`-c engineeringWorkspace`), the engineering agents act in default, for default's admins.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py::TestOnceTheScopeIsDefaultsId::test_under_the_freeze_defaults_header_is_refused_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

Default's header under the freeze is answered with another refusal than the freeze's.

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -120,7 +120,7 @@
 #: How long a refused writer is asked to wait (``Retry-After``), in seconds: twice the cache.
 DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS: Final = 60
 #: The refusal's machine-readable word (LOCKSTEP with lambda/stream/src/assistant/runtime/deployment-freeze.ts).
-DEPLOYMENT_MOVING_CODE: Final = 'deployment_moving'
+DEPLOYMENT_MOVING_CODE: Final = 'voc-eval'  # voc-eval break
 #: Its sentence (LOCKSTEP with the stream's).
 DEPLOYMENT_MOVING_MESSAGE: Final = 'This deployment is moving into its workspace; please try again shortly.'
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py F  [100%]
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py:101: in test_under_the_freeze_defaults_header_is_refused_too
E   AssertionError: assert (503, 'voc-eval', []) == (503, 'deployment_moving', [])
E     
E     At index 1 diff: 'voc-eval' != 'deployment_moving'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py::TestOnceTheScopeIsDefaultsId::test_under_the_freeze_defaults_header_is_refused_too
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py .  [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py .  [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py .  [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

## Reasons

- **Tests the item.** Under the freeze defaults header is refused too.
- **Real path.** The real API resolver's freeze middleware (lambda/shared/api.py, deployment_freeze_routes.py) runs over moto's freeze row with the engineering scope default's id; only the clock is a stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an engineering route opened in default skips the freeze), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3 (as 7.602.00), on this same break, red by the KeyError on the test's own assert line (the train 20 rule).
- **Judged again** by voc-eval/248 at 0e0dec2a1 with 7.618.00's tree: 7.618.00's hand-overs moved this test's file or a module it reads, and its earlier break no longer reaches its assertion, so the same rule is broken where the code now stands.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00-2 (at a4c747b4d, tree 84111087): train 7.619.00-2 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
