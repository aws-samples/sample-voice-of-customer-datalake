---
item: 7.407.00
test: voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_the_node_lambdas_run_the_pins_major
digest: 1392ef9a48bae6bebf8ac1584f078986f4c087174b63f7f4884ef2252cd19680
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/node26
sha: 688a5a0a4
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

Node.js 26 everywhere on this branch, pinned to one version, 26.13.1 (the owner, 2026-12-06: "move voc-multiplayer to Python 3.15 and Node 26", after main's 7.07.00 moved main to Node 26).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_the_node_lambdas_run_the_pins_major
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 17's staged tree (the `tree` above, 7.407.00 staged at aa999a39c), on Python 3.15.2. The author's tree was not edited.

## Break

One Node Lambda (the plan step's) runs another major than the pin's (24, the pin 26.13.1).

```diff
diff --git a/voc-datalake/lib/stacks/plan-step-lambda.ts b/voc-datalake/lib/stacks/plan-step-lambda.ts
--- a/voc-datalake/lib/stacks/plan-step-lambda.ts
+++ b/voc-datalake/lib/stacks/plan-step-lambda.ts
@@ -101,7 +101,7 @@
     entry: path.join(STREAM_ROOT, 'src/plan-step/handler.ts'),
     depsLockFilePath: path.join(STREAM_ROOT, 'package-lock.json'),
     handler: 'handler',
-    runtime: lambda.Runtime.NODEJS_26_X,
+    runtime: lambda.Runtime.NODEJS_24_X,
     architecture: lambda.Architecture.ARM_64,
     role,
     // Like the streaming assistant: a think step is a bounded tool loop.
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py F          [100%]
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py:114: in test_the_node_lambdas_run_the_pins_major
E   AssertionError: assert {'24', '26'} == {'26'}
E     
E     Extra items in the left set:
E     '24'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_the_node_lambdas_run_the_pins_major
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `plan-step-lambda.ts` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The node lambdas run the pins major.
- **Real path.** The repository's own pin files, stacks and package manifests read as the test reads them; nothing of the rule under test mocked.
- **Not a tautology.** The expected majors and ranges are the pin's, read from `.nvmrc`, and the test's literal floor, not values the code under test computed.
- **Fails on the break.** With the break (one Node Lambda (the plan step's) runs another major than the pin's (24, the pin 26.13.1)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/246 on voc-lead's train 17 as 7.407.00 (at aa999a39c, tree 0f0f4670), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.407.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
