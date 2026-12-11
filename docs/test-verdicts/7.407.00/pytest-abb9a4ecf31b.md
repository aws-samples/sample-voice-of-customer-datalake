---
item: 7.407.00
test: voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_every_package_takes_the_pins_major_and_no_other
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_every_package_takes_the_pins_major_and_no_other
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 17's staged tree (the `tree` above, 7.407.00 staged at aa999a39c), on Python 3.15.2. The author's tree was not edited.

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
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `package.json` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every package takes the pins major and no other.
- **Real path.** The repository's own pin files, stacks and package manifests read as the test reads them; nothing of the rule under test mocked.
- **Not a tautology.** The expected majors and ranges are the pin's, read from `.nvmrc`, and the test's literal floor, not values the code under test computed.
- **Fails on the break.** With the break (one package (the stream's) takes another major than the pin's (`<28`, the pin's major 26)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/246 on voc-lead's train 17 as 7.407.00 (at aa999a39c, tree 0f0f4670), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.407.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
