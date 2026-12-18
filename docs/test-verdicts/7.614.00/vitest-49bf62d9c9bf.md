---
item: 7.614.00
test: voc-datalake/lib/stacks/engineering-fable-retention.test.ts::the Bedrock data retention resource > hands its read-back to the runtime, the start and the delivery as ENGINEERING_FABLE_RETENTION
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention.test.ts -t '^the Bedrock data retention resource > hands its read-back to the runtime, the start and the delivery as ENGINEERING_FABLE_RETENTION$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The record parameter holds the mode, not the record (a refused put's mark lost).

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -243,7 +243,7 @@
   new ssm.StringParameter(scope, 'FableRetentionRecord', {
     parameterName: fableRetentionParameterName(props.parameterPrefix),
     // (the mode, and after a refused put `;put-refused=<code>`, which the Agents API's readiness names)
-    stringValue: resource.getAttString('record'),
+    stringValue: resource.getAttString('mode'), // voc-eval break
     description: 'The account\'s Bedrock data retention mode as the deployment read it back (Fable 5.2 runs at aws_review)',
   });
   outputs(scope, resource);
```

## Red

```
     × hands its read-back to the runtime, the start and the delivery as ENGINEERING_FABLE_RETENTION 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 17 skipped (18)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > hands its read-back to the runtime, the start and the delivery as ENGINEERING_FABLE_RETENTION
AssertionError: Template has 1 resources with type AWS::SSM::Parameter, but none match as expected.
 ❯ lib/stacks/engineering-fable-retention.test.ts:166:17
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > hands its read-back to the runtime, the start and the delivery as ENGINEERING_FABLE_RETENTION 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > hands its read-back to the runtime, the start and the delivery as ENGINEERING_FABLE_RETENTION 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > hands its read-back to the runtime, the start and the delivery as ENGINEERING_FABLE_RETENTION 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Hands its read-back to the runtime, the start and the delivery as ENGINEERING_FABLE_RETENTION.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the record parameter holds the mode, not the record (a refused put's mark lost)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
