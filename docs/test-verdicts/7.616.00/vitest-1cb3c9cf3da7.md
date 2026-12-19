---
item: 7.616.00
test: voc-datalake/lib/stacks/engineering-fable-retention.test.ts::the Bedrock data retention resource > grants the Agents API GetParameter on that ARN alone, and no other role in VocApiStack anything on it
digest: 869b6e526a820095c49a960f22ff0a0183961c6b0afaf49c77a616f60f0cb94b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention.test.ts -t '^the Bedrock data retention resource > grants the Agents API GetParameter on that ARN alone, and no other role in VocApiStack anything on it$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The Agents API is not granted the read.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -317,7 +317,7 @@
     description: 'The Agents API reads the Bedrock data retention record VocProcessingStack writes (GetParameter, one '
       + 'String parameter)',
     statements: [new iam.PolicyStatement({
-      sid: 'FableRetentionRecordRead', actions: ['ssm:GetParameter'],
+      sid: 'FableRetentionRecordRead', actions: ['ssm:DescribeParameters'],
       resources: [stack.formatArn({
         service: 'ssm', resource: 'parameter', resourceName: name.slice(1), arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME,
       })],
```

## Red

```
     × grants the Agents API GetParameter on that ARN alone, and no other role in VocApiStack anything on it 897ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > grants the Agents API GetParameter on that ARN alone, and no other role in VocApiStack anything on it
AssertionError: expected [ { agentsApi: true, …(1) } ] to strictly equal [ { agentsApi: true, …(1) } ]
- Expected
+ Received
-       "Action": "ssm:GetParameter",
+       "Action": "ssm:DescribeParameters",
+       "Sid": "FableRetentionRecordRead",
 ❯ lib/stacks/engineering-fable-retention.test.ts:287:45
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > grants the Agents API GetParameter on that ARN alone, and no other role in VocApiStack anything on it 892ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > grants the Agents API GetParameter on that ARN alone, and no other role in VocApiStack anything on it 903ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > grants the Agents API GetParameter on that ARN alone, and no other role in VocApiStack anything on it 945ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Grants the Agents API GetParameter on that ARN alone, and no other role in VocApiStack anything on it.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the Agents API is not granted the read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
