---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_read_goes_on_and_never_reads_the_freeze
digest: 601769f049ca41a3d1ad87a874512d324fa0013dc8a98c7a2809def1deee3d04
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 0016572fe
tree: 10a609b63fa153e73ed4d3721965ff7a1d40c5fb
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_read_goes_on_and_never_reads_the_freeze
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

the middleware asks the freeze on every plain read too, before letting it through

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -399,6 +399,7 @@
     route = matched_route_key(app)
     if event.http_method.upper() not in deployment_freeze.WRITE_METHODS and not deployment_freeze_routes.writes_on_read(
             route):
+        deployment_freeze.read_may_write(deployment_freeze.named_workspace(event.raw_event))  # voc-eval break
         return next_middleware(app)
     workspace = deployment_freeze.named_workspace(event.raw_event)
     if deployment_freeze_routes.exempt(route):
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_freeze.py F                     [100%]
voc-datalake/lambda/shared/test/test_api_freeze.py:211: in test_a_read_goes_on_and_never_reads_the_freeze
E   assert 1 == 0
E    +  where 1 = <shared.test.freeze_fixtures.Reads object at 0xea122360a660>.count
FAILED voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_read_goes_on_and_never_reads_the_freeze
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_freeze.py .                     [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_freeze.py .                     [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_api_freeze.py .                     [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A read goes on and never reads the freeze.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the middleware asks the freeze on every plain read too, before letting it through), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
