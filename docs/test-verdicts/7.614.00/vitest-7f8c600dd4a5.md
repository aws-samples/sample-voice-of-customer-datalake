---
item: 7.614.00
test: voc-datalake/lib/stacks/engineering-fable-retention.test.ts::the Bedrock data retention resource > is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere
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

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention.test.ts -t '^the Bedrock data retention resource > is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The resource is made under -c inferenceScope=eu.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -181,7 +181,7 @@
  * `ENGINEERING_FABLE_RETENTION` (Fable refused).
  */
 function fableRetentionApplies(scope: Construct, roles: readonly string[]): boolean {
-  return inferenceScopeOf(scope) !== 'eu'
+  return (inferenceScopeOf(scope) as string) !== 'xx'
     && roles.some((role) => role !== NEVER_LAUNCHED && agentModelsOf(scope, role, roles).length > 0);
 }
```

## Red

```
     × is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere 6001ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere
AssertionError: expected '{"Description":"VoC Data Lake - API &…' not to contain 'Custom::FableRetention'
- Expected
+ Received
- Custom::FableRetention
+ {"Description":"VoC Data Lake - API & Frontend (API Gateway, Lambda, S3 Deploy) (uksb-0q2jyqfvlm)(tag:VocApiStack)","Resources":{"ApiDepsLayer07D4211E":{"Type":"AWS::Lambda::LayerVersion","Properties":{"CompatibleArchitectures":["arm64"],"CompatibleRuntimes":["python3.15"],"Content":{"S3Bucket":"c
+ {"Description":"VoC Data Lake - Core Infrastructure (Storage, Auth, Frontend Hosting) (uksb-0q2jyqfvlm)(tag:VocCoreStack)","Resources":{"VocKmsKeyDC572AD1":{"Type":"AWS::KMS::Key","Properties":{"Description":"KMS key for VoC Data Lake encryption","EnableKeyRotation":true,"KeyPolicy":{"Statement":[
+ {"Description":"VoC Data Lake - Ingestion Layer (Lambda, EventBridge, SQS) (uksb-0q2jyqfvlm)(tag:VocIngestionStack)","Resources":{"S3ImportBucket676867E6":{"Type":"AWS::S3::Bucket","Properties":{"BucketEncryption":{"ServerSideEncryptionConfiguration":[{"ServerSideEncryptionByDefault":{"KMSMasterKe
+ {"Description":"VoC Data Lake - Processing Layer (Lambda, Bedrock, Step Functions) (uksb-0q2jyqfvlm)(tag:VocProcessingStack)","Resources":{"ProcessingDepsLayer5DE118F3":{"Type":"AWS::Lambda::LayerVersion","Properties":{"CompatibleArchitectures":["arm64"],"CompatibleRuntimes":["python3.15"],"Conten
 ❯ lib/stacks/engineering-fable-retention.test.ts:333:22
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere 6023ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere 6049ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere 6448ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Is not made under -c inferenceScope=eu: no resource, no record, no variable anywhere.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the resource is made under -c inferenceScope=eu), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
