---
item: 7.291.00
test: voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_every_package_takes_the_pins_major_and_no_other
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_every_package_takes_the_pins_major_and_no_other
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs`, `.github`, `tools` and root Node files were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b2146e06e, the carry's base.

## Break

One package (the stream's) takes another major than the pin's (`<28`, the pin's major 26).

```diff
diff --git a/voc-datalake/lambda/stream/package.json b/voc-datalake/lambda/stream/package.json
--- a/voc-datalake/lambda/stream/package.json
+++ b/voc-datalake/lambda/stream/package.json
@@ -13,7 +13,7 @@
     "evals": "vite build --ssr src/evals/cli.ts --outDir dist/evals-cli --emptyOutDir --logLevel error && node dist/evals-cli/cli.js"
   },
   "engines": {
-    "node": ">=26.13.0 <27"
+    "node": ">=26.13.0 <28"
   },
   "dependencies": {
     "@ag-ui/core": "1.0.5",
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py F          [100%]
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py:128: in test_every_package_takes_the_pins_major_and_no_other
E   AssertionError: assert ({'package.js...', ...}, '26') == ({'package.js...', ...}, '26')
E     
E     At index 0 diff: {'package.json': '>=26.13.0 <27', 'tools/kiro-acp-bridge/package.json': '>=26.13.0 <27', 'voc-datalake/package.json': '>=26.13.0 <27', 'voc-datalake/frontend/package.json': '>=26.13.0 <27', 'voc-datalake/frontend/e2e/package.json': '>=26.13.0 <27', 'voc-datalake/lambda/stream/package.json': '>=26.13.0 <28'} != {'package.json': '>=26.13.0 <27', 'tools/kiro-acp-bridge/package.
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_every_package_takes_the_pins_major_and_no_other
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `package.json` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.32s =========================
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
- **Re-recorded** by voc-eval/246 on voc-lead's train 17 (at aa999a39c, 7.407.00 staged): 7.407.00 moved the pin to Node 26.13.1, which moved this test's digest and the lines its earlier Break named. The Break above is the earlier verdict's own wall at Node 26; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.291.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
