---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_read_goes_on_and_never_reads_the_freeze
digest: a6980b384bf0d265022b77937993e316160df48ffc4b0405fc68a826d67918ed
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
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
@@ -402,6 +402,7 @@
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
________________ test_a_read_goes_on_and_never_reads_the_freeze ________________
<scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py:257: in test_a_read_goes_on_and_never_reads_the_freeze
    assert reads.count == 0
E   assert 1 == 0
E    +  where 1 = <shared.test.freeze_fixtures.Reads object at 0xfa77f6f22a50>.count
FAILED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_read_goes_on_and_never_reads_the_freeze
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_api_freeze.py::test_a_read_goes_on_and_never_reads_the_freeze
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** A read goes on and never reads the freeze.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the middleware asks the freeze on every plain read too, before letting it through), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 2ed38228 at 724b6aa1f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 51 (at 724b6aa1f) as 7.551.00, taken for voc-eval/248 (voc-eval's 21:53 note, which left 7.566.00's moved entries to voc-eval2): a later carry edited this test's file or its chain, which moved its digest.
