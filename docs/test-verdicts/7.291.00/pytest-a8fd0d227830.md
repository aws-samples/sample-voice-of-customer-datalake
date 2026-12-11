---
item: 7.291.00
test: voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_the_node_lambdas_run_the_pins_major
digest: 1392ef9a48bae6bebf8ac1584f078986f4c087174b63f7f4884ef2252cd19680
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

Node.js 24 everywhere, pinned to one exact version, 24.22.3 (the owner: "move all to 24 and pin it"): the root `.nvmrc` and `.node-version` name it, every workflow's setup-node sets it up, the Node Lambdas run its major, the agent images install it, and every Node package's `engines` takes its major only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_the_node_lambdas_run_the_pins_major
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs`, `.github`, `tools` and root Node files were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b2146e06e, the carry's base.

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
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The node lambdas run the pins major.
- **Real path.** The repository's own files, read as the platform reads them: `.nvmrc`, `.node-version`, `.github/workflows/*.yml`, the CDK stacks under `lib/`, the agent images' Dockerfiles and the six packages' `package.json`; nothing mocked.
- **Not a tautology.** The expected versions are read from the pin (`.nvmrc`) and the test's literal floor, never from the file under check.
- **Fails on the break.** With the break (the plan step's Lambda runs Node 26, not the pin's major), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/214 on voc-lead's carry of voc-mp-c's a38cfe24e as 7.291.00 (tree ac537e10, at b2146e06e), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/215 on voc-lead's carry of voc-mp-c's a38cfe24e as 7.291.00 (tree 53fe1cb0, at b2146e06e): its file changed with voc-lead's landing lint fix (the same assertion), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/246 on voc-lead's train 17 (at aa999a39c, 7.407.00 staged): 7.407.00 moved the pin to Node 26.13.1, which moved this test's digest and the lines its earlier Break named. The Break above is the earlier verdict's own wall at Node 26; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.291.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
