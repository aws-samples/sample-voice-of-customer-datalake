---
item: 7.614.00
test: voc-datalake/lib/utils/python-layer-bundling.test.ts::lockstep with scripts/build-layers.sh > manual builds keep the SDK of exactly the layers the stacks build with keepSdk (7.614.00)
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/utils/python-layer-bundling.test.ts -t '^lockstep with scripts\/build-layers\.sh > manual builds keep the SDK of exactly the layers the stacks build with keepSdk \(7\.614\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The stacks' SDK layers are not build-layers.sh's.

```diff
diff --git a/voc-datalake/lib/utils/python-layer-bundling.ts b/voc-datalake/lib/utils/python-layer-bundling.ts
--- a/voc-datalake/lib/utils/python-layer-bundling.ts
+++ b/voc-datalake/lib/utils/python-layer-bundling.ts
@@ -50,7 +50,7 @@
  * `SDK_LAYERS` (the lockstep test holds the two equal). The Bedrock data retention resource's
  * (engineering-fable-retention.ts), whose operations the runtime's botocore may not know.
  */
-export const SDK_LAYERS: readonly string[] = ['bedrock-sdk-deps'];
+export const SDK_LAYERS: readonly string[] = ['bedrock-sdk-deps', 'processing-deps']; // voc-eval break
 
 /** The strip steps, rooted at `pythonDir` (`/asset-output/python` here, `/var/task/python` in build-layers.sh);
  *  `keepSdk` (7.614.00): only what never runs, the SDK closure kept. */
```

## Red

```
     × manual builds keep the SDK of exactly the layers the stacks build with keepSdk (7.614.00) 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/utils/python-layer-bundling.test.ts > lockstep with scripts/build-layers.sh > manual builds keep the SDK of exactly the layers the stacks build with keepSdk (7.614.00)
AssertionError: expected '#!/bin/bash\n# Build Lambda layers fo…' to contain 'SDK_LAYERS="bedrock-sdk-deps processi…'
- Expected
+ Received
- SDK_LAYERS="bedrock-sdk-deps processing-deps"
+ #!/bin/bash
+ # Build Lambda layers for Linux ARM64 (Graviton) compatibility.
+ # This ensures native dependencies (like pydantic-core) are compiled for Lambda's ARM64 environment.
+ #
+ # Container runtime: defaults to Docker, but honors the same override the CDK
+ # deploys already use — either of:
+ #   CONTAINER_CMD=finch ./scripts/build-layers.sh
+ #   CDK_DOCKER=finch    ./scripts/build-layers.sh
+ # (Finch is a drop-in replacement for `docker run` for this use case.)
+ #
+ # Unchanged layers are skipped: each built layer gets a stamp file
+ # (<layer>/.build-stamp, gitignored, excluded from the CDK asset) holding a
+ # SHA-256 of everything that determines the build — the layer's
+ # requirements*.txt, the install recipe below, the build image (Python
+ # version) and the platform. Same hash and a built python/ dir → the layer is
+ # skipped with one log line. A missing or unreadable stamp rebuilds, and so
+ # does a stamp older than 7 days (LAYER_STAMP_MAX_AGE_DAYS): a requirements
+ # line without an exact pin (`>=`) would otherwise keep the version it
+ # resolved to on the first build forever, missing every later fix. Force a
+ # full rebuild with either of:
+ #   FORCE_LAYER_BUILD=1 ./scripts/build-layers.sh
+ #   ./scripts/build-layers.sh --force
+ # (The `:latest` image tag can move without the hash changing; force a rebuild
+ # after pulling a new build image.)
+ set -e
+ CONTAINER_CMD="${CONTAINER_CMD:-${CDK_DOCKER:-docker}}"
+ SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
+ PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
+ # LAYERS_DIR is overridable for lib/utils/build-layers-script.test.ts only.
+ LAYERS_DIR="${LAYERS_DIR:-$PROJECT_ROOT/lambda/layers}"
+ STAMP_NAME=".build-stamp"
```

## Green

After `python-layer-bundling.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/utils/python-layer-bundling.test.ts > lockstep with scripts/build-layers.sh > manual builds keep the SDK of exactly the layers the stacks build with keepSdk (7.614.00) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/utils/python-layer-bundling.test.ts > lockstep with scripts/build-layers.sh > manual builds keep the SDK of exactly the layers the stacks build with keepSdk (7.614.00) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/utils/python-layer-bundling.test.ts > lockstep with scripts/build-layers.sh > manual builds keep the SDK of exactly the layers the stacks build with keepSdk (7.614.00) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Manual builds keep the SDK of exactly the layers the stacks build with keepSdk (7.614.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the stacks' SDK layers are not build-layers.sh's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
