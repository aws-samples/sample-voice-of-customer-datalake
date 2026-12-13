---
item: 7.590.00
test: voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py::TestOnceTheScopeIsDefaultsId::test_under_the_freeze_defaults_header_is_refused_too
digest: 7a9c0ba5771e5e19c3ea9502430176e7a433caa8d9d2bb2908bf11814effcde3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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

An engineering route opened in default skips the freeze.

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -414,6 +414,8 @@
         # write naming no workspace and a route that ignores the header answer a non-retryable 409, a shared route
         # goes on; with a header only a route moved even with one is refused (route split, slice A), but an
         # engineering route with the engineering scope's own header once that scope is default's id (3g3-c slice 3a).
+        if workspace is not None and deployment_freeze_routes.opened_in(route, workspace):  # voc-eval break
+            return next_middleware(app)
         route_class = deployment_freeze_routes.class_of(route)
         if workspace is not None and (route_class != deployment_freeze.ROUTE_MOVED_EVEN
                                       or deployment_freeze_routes.opened_in(route, workspace)):
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py F  [100%]
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py:101: in test_under_the_freeze_defaults_header_is_refused_too
E   KeyError: 'code'
FAILED voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py::TestOnceTheScopeIsDefaultsId::test_under_the_freeze_defaults_header_is_refused_too
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py .  [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py .  [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_engineering_routes_in_default.py .  [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Under the freeze defaults header is refused too.
- **Real path.** The real API resolver's freeze middleware (lambda/shared/api.py, deployment_freeze_routes.py) runs over moto's freeze row with the engineering scope default's id; only the clock is a stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an engineering route opened in default skips the freeze), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.590.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 7699e38e3 (as 7.602.00), on this same break, red by the KeyError on the test's own assert line (the train 20 rule).
