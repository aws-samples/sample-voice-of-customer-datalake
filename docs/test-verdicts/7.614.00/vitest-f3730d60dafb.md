---
item: 7.614.00
test: voc-datalake/lib/stacks/engineering-fable-retention.test.ts::the Bedrock data retention resource > runs its handler on a layer of its own that keeps the SDK, from its own small directory
digest: 102e3b31ae785ddd1ab8cf9368d478a25c406213f107af0e55a4aebf4cd5de64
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention.test.ts -t '^the Bedrock data retention resource > runs its handler on a layer of its own that keeps the SDK, from its own small directory$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The resource's function times out at 4 minutes, not 5.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -217,7 +217,7 @@
     layers: [layer],
     // (5 minutes: the handler starts no call and makes no wait under its last 30 s, each call within its client's
     // short timeouts: fable_retention.py MIN_LEFT_SECONDS, CLIENT_CONFIG)
-    timeout: cdk.Duration.minutes(5),
+    timeout: cdk.Duration.minutes(4), // voc-eval break
     description: 'Sets Bedrock data retention to aws_review from a lower mode for Fable 5.2, reads it back',
     logGroup: lambdaLogGroup(stack, 'FableRetentionLambdaLogs'),
   });
```

## Red

```
     × runs its handler on a layer of its own that keeps the SDK, from its own small directory 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 17 skipped (18)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > runs its handler on a layer of its own that keeps the SDK, from its own small directory
AssertionError: expected { Architectures: [ 'arm64' ], …(9) } to match object { Runtime: 'python3.15', …(2) }
- Expected
+ Received
-   "Timeout": 300,
+   "Timeout": 240,
 ❯ lib/stacks/engineering-fable-retention.test.ts:139:28
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > runs its handler on a layer of its own that keeps the SDK, from its own small directory 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > runs its handler on a layer of its own that keeps the SDK, from its own small directory 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > runs its handler on a layer of its own that keeps the SDK, from its own small directory 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Runs its handler on a layer of its own that keeps the SDK, from its own small directory.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the resource's function times out at 4 minutes, not 5), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
