---
item: 7.614.00
test: voc-datalake/lib/utils/python-layer-bundling.test.ts::pythonLayerCode for a layer that ships its own SDK (7.614.00, keepSdk) > keeps boto3, botocore and their closure (a matched pair, vendored together)
digest: 619dd57f2321d0b27c3ca963da9b14de4e4bba46dc3d85ecd92618dea6445788
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 12f9613e8
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/utils/python-layer-bundling.test.ts -t '^pythonLayerCode for a layer that ships its own SDK \(7\.614\.00, keepSdk\) > keeps boto3, botocore and their closure \(a matched pair, vendored together\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A keepSdk layer is stripped of the SDK too.

```diff
diff --git a/voc-datalake/lib/utils/python-layer-bundling.ts b/voc-datalake/lib/utils/python-layer-bundling.ts
--- a/voc-datalake/lib/utils/python-layer-bundling.ts
+++ b/voc-datalake/lib/utils/python-layer-bundling.ts
@@ -55,7 +55,7 @@
 /** The strip steps, rooted at `pythonDir` (`/asset-output/python` here, `/var/task/python` in build-layers.sh);
  *  `keepSdk` (7.614.00): only what never runs, the SDK closure kept. */
 export function layerStripSteps(pythonDir: string, keepSdk = false): string {
-  const entries: readonly string[] = keepSdk ? NEVER_RUNS : LAYER_STRIP;
+  const entries: readonly string[] = keepSdk ? LAYER_STRIP : LAYER_STRIP; // voc-eval break
   const targets = entries.map((entry) => `${pythonDir}/${entry}`).join(' ');
   return `rm -rf ${targets}`
     + ` && find ${pythonDir} -name "*.pyi" -type f -delete`
```

## Red

```
     × keeps boto3, botocore and their closure (a matched pair, vendored together) 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/utils/python-layer-bundling.test.ts > pythonLayerCode for a layer that ships its own SDK (7.614.00, keepSdk) > keeps boto3, botocore and their closure (a matched pair, vendored together)
AssertionError: expected 'bash -c venv="$(mktemp -d)" && python…' not to contain '/asset-output/python/boto3 '
 ❯ lib/utils/python-layer-bundling.test.ts:103:27
```

## Green

After `python-layer-bundling.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/utils/python-layer-bundling.test.ts > pythonLayerCode for a layer that ships its own SDK (7.614.00, keepSdk) > keeps boto3, botocore and their closure (a matched pair, vendored together) 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/utils/python-layer-bundling.test.ts > pythonLayerCode for a layer that ships its own SDK (7.614.00, keepSdk) > keeps boto3, botocore and their closure (a matched pair, vendored together) 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/utils/python-layer-bundling.test.ts > pythonLayerCode for a layer that ships its own SDK (7.614.00, keepSdk) > keeps boto3, botocore and their closure (a matched pair, vendored together) 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Keeps boto3, botocore and their closure (a matched pair, vendored together).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a keepSdk layer is stripped of the SDK too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
