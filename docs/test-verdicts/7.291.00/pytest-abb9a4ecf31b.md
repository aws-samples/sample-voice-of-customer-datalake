---
item: 7.291.00
test: voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_every_package_takes_the_pins_major_and_no_other
digest: f14291f4624bdce041584e2b928fa63ae0ebbe812bc4be03200722e601640ae1
verdict: ACCEPT
evaluator: voc-eval/215
author: voc-mp-c/author
sha: b2146e06e
tree: 53fe1cb0b92ecb3bb32a27c260b0db991948982f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_every_package_takes_the_pins_major_and_no_other
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs`, `.github`, `tools` and root Node files were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b2146e06e, the carry's base.

## Break

The stream package's engines take Node 25 too.

```diff
diff --git a/voc-datalake/lambda/stream/package.json b/voc-datalake/lambda/stream/package.json
--- a/voc-datalake/lambda/stream/package.json
+++ b/voc-datalake/lambda/stream/package.json
@@ -13,7 +13,7 @@
     "evals": "vite build --ssr src/evals/cli.ts --outDir dist/evals-cli --emptyOutDir --logLevel error && node dist/evals-cli/cli.js"
   },
   "engines": {
-    "node": ">=24.15.0 <25"
+    "node": ">=24.15.0 <26"
   },
   "dependencies": {
     "@ag-ui/core": "1.0.3",
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py F          [100%]
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py:128: in test_every_package_takes_the_pins_major_and_no_other
E   AssertionError: assert ({'package.js...', ...}, '24') == ({'package.js...', ...}, '24')
E     
E     At index 0 diff: {'package.json': '>=24.15.0 <25', 'tools/kiro-acp-bridge/package.json': '>=24.15.0 <25', 'voc-datalake/package.json': '>=24.15.0 <25', 'voc-datalake/frontend/package.json': '>=24.15.0 <25', 'voc-datalake/frontend/e2e/package.json': '>=24.15.0 <25', 'voc-datalake/lambda/stream/package.json': '>=24.15.0 <26'} != {'package.json': '>=24.15.0 <25', 'tools/kiro-acp-bridge/package.
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_every_package_takes_the_pins_major_and_no_other
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `package.json` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every package takes the pins major and no other.
- **Real path.** The repository's own files, read as the platform reads them: `.nvmrc`, `.node-version`, `.github/workflows/*.yml`, the CDK stacks under `lib/`, the agent images' Dockerfiles and the six packages' `package.json`; nothing mocked.
- **Not a tautology.** The expected versions are read from the pin (`.nvmrc`) and the test's literal floor, never from the file under check.
- **Fails on the break.** With the break (the stream package's engines take Node 25 too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/214 on voc-lead's carry of voc-mp-c's a38cfe24e as 7.291.00 (tree ac537e10, at b2146e06e), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/215 on voc-lead's carry of voc-mp-c's a38cfe24e as 7.291.00 (tree 53fe1cb0, at b2146e06e): its file changed with voc-lead's landing lint fix (the same assertion), which moved its digest. The Break, Red and Green above are this run's.
