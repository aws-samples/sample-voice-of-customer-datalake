---
item: 7.614.00
test: voc-datalake/lib/stacks/engineering-fable-retention.test.ts::the Bedrock data retention resource > is on by default: one resource, switch on, for Fable 5.2's foundation model in the stack's region
digest: 107c545a5859d0a71ae30823ca7df28925a8799316855187aa054713e2328497
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention.test.ts -t '^the Bedrock data retention resource > is on by default: one resource, switch on, for Fable 5\.2'"'"'s foundation model in the stack'"'"'s region$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The switch is off by default.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -192,7 +192,7 @@
 
 /** `-c engineeringFableRetention`, strictly parsed (a typo fails the synth, never the opposite deployed). */
 function fableRetentionOn(scope: Construct): boolean {
-  return booleanContextFlag(scope.node.tryGetContext(FABLE_RETENTION_CONTEXT), FABLE_RETENTION_CONTEXT, true,
+  return booleanContextFlag(scope.node.tryGetContext(FABLE_RETENTION_CONTEXT), FABLE_RETENTION_CONTEXT, false, // voc-eval break
     `Use -c ${FABLE_RETENTION_CONTEXT}=true (the default) or false.`);
 }
```

## Red

```
     × is on by default: one resource, switch on, for Fable 5.2's foundation model in the stack's region 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > is on by default: one resource, switch on, for Fable 5.2's foundation model in the stack's region
AssertionError: expected { ServiceToken: { …(1) }, …(4) } to match object { region: 'us-east-1', …(2) }
- Expected
+ Received
-   "setMode": "true",
+   "setMode": "false",
 ❯ lib/stacks/engineering-fable-retention.test.ts:166:38
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > is on by default: one resource, switch on, for Fable 5.2's foundation model in the stack's region 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > is on by default: one resource, switch on, for Fable 5.2's foundation model in the stack's region 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > is on by default: one resource, switch on, for Fable 5.2's foundation model in the stack's region 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Is on by default: one resource, switch on, for Fable 5.2's foundation model in the stack's region.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the switch is off by default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
