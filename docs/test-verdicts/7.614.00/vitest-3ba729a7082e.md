---
item: 7.614.00
test: voc-datalake/lib/stacks/engineering-fable-retention.test.ts::the Bedrock data retention resource > is not made where no native role is granted Fable (every role on Kiro)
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention.test.ts -t '^the Bedrock data retention resource > is not made where no native role is granted Fable \(every role on Kiro\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The resource is made where every role is on Kiro.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -187,7 +187,7 @@
  */
 export function fableRetentionApplies(scope: Construct, roles: readonly string[]): boolean {
   return inferenceScopeOf(scope) !== 'eu'
-    && roles.some((role) => role !== NEVER_LAUNCHED && agentModelsOf(scope, role, roles).length > 0);
+    && roles.some((role) => role !== NEVER_LAUNCHED); // voc-eval break
 }
 
 /** `-c engineeringFableRetention`, strictly parsed (a typo fails the synth, never the opposite deployed). */
```

## Red

```
     × is not made where no native role is granted Fable (every role on Kiro) 2088ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > is not made where no native role is granted Fable (every role on Kiro)
AssertionError: expected { …(1) } to strictly equal {}
- Expected
+ Received
- {}
+ {
+   "EngineeringRuntimeFableRetentionA993F180": {
+     "DeletionPolicy": "Delete",
+     "Properties": {
+       "ServiceToken": {
+         "Fn::GetAtt": [
+           "EngineeringRuntimeFableRetentionProviderframeworkonEventBFC3640E",
+           "Arn",
+         ],
+       },
+       "fableModelId": "anthropic.claude-fable-5-2",
+       "notice": "This deployment sets Amazon Bedrock's data retention in us-east-1 to aws_review for the whole account, which lets AWS review prompts and responses for abuse and keep Claude Fable 5.2's request data (its inputs and outputs) within AWS for up to 30 days, so that Fable 5.2 can run. I
+       "region": "us-east-1",
+       "setMode": "true",
+     },
+     "Type": "Custom::FableRetention",
+     "UpdateReplacePolicy": "Delete",
+   },
+ }
 ❯ lib/stacks/engineering-fable-retention.test.ts:180:42
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > is not made where no native role is granted Fable (every role on Kiro) 3047ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > is not made where no native role is granted Fable (every role on Kiro) 3047ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > is not made where no native role is granted Fable (every role on Kiro) 3026ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Is not made where no native role is granted Fable (every role on Kiro).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the resource is made where every role is on Kiro), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
