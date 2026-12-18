---
item: 7.594.00
test: voc-datalake/lib/app-exact-grants.test.ts::exact grants over the app > no identity policy grants a version's tagging, by name or by wildcard (D1, 7.594.00)
digest: fbf8ef67717d22cc1d3cacdf723584616cd4e56d3dfc7a78ca31327cbe6edfc2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: ab80989d4d0395ad4675c7ef541dc4a7164ec3b7
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Train 60 (voc-lead's 07:59): the voice scratch's untagged-write deny, owed since 7.587.00's landing review, a release after the writers that tag (the relay and the projects API, deployed with train 59); and its D1 fix: the raw bucket's two tag-outside denies refuse `s3:PutObjectVersionTagging` too, and no role is granted it, so no raw/ or silver/ version can be tagged to expire.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/app-exact-grants.test.ts -t '^exact grants over the app > no identity policy grants a version'"'"'s tagging, by name or by wildcard \(D1, 7\.594\.00\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake` of a scratch tree whose `voc-datalake` was made equal to f48e8a99a (the `tree` above), recorded at f48e8a99a.

## Break

Exact grants keep s3:PutObjectVersionTagging, which grantPut carries.

```diff
diff --git a/voc-datalake/lib/utils/exact-grants.ts b/voc-datalake/lib/utils/exact-grants.ts
--- a/voc-datalake/lib/utils/exact-grants.ts
+++ b/voc-datalake/lib/utils/exact-grants.ts
@@ -116,7 +116,7 @@
 function exactActions(actions: readonly string[], needs: readonly GrantNeeds[], extra: Set<string>): string[] {
   const out = new Set<string>();
   for (const action of actions) {
-    if (DROPPED_ACTIONS.has(action)) continue;
+    // voc-eval break: DROPPED_ACTIONS no longer dropped
     if (!isGrantWildcard(action)) {
       out.add(action);
       continue;
```

## Red

```
 ❯ lib/app-exact-grants.test.ts (9 tests | 1 failed | 8 skipped) 35ms
   ❯ exact grants over the app (9)
     × no identity policy grants a version's tagging, by name or by wildcard (D1, 7.594.00) 20ms
 Test Files  1 failed (1)
      Tests  1 failed | 8 skipped (9)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/app-exact-grants.test.ts > exact grants over the app > no identity policy grants a version's tagging, by name or by wildcard (D1, 7.594.00)
AssertionError: expected [ …(20) ] to strictly equal []
- Expected
+ Received
- []
+ [
+   "VocApiStack/ManualImportLambdaRoleDefaultPolicy57EAF73A",
+   "VocApiStack/SettingsLambdaRoleDefaultPolicy5A7A3024",
+   "VocApiStack/FeedbackFormLambdaRoleDefaultPolicy9DC7DCC9",
+   "VocApiStack/DocumentGeneratorRoleDefaultPolicy301B9DBF",
+   "VocApiStack/PersonaImporterRoleDefaultPolicy84CA5A8F",
+   "VocApiStack/EngagementLambdaRoleDefaultPolicyF2A32D0A",
+   "VocApiStack/MemoryLambdaRoleDefaultPolicy55DE2292",
+   "VocApiStack/S3ImportLambdaRoleDefaultPolicy72DE1633",
+   "VocApiStack/DataExplorerLambdaRoleDefaultPolicy475D60E8",
+   "VocApiStack/WebhookLambdaRoleDefaultPolicyE34E10E9",
+   "VocApiStack/CustomCDKBucketDeployment8693BB64968944B69AAFB0CC9EB8756C1024MiBServiceRoleDefaultPolicy0801355D",
+   "VocIngestionStack/IngestorRoleAppReviewsAndroidDefaultPolicyB3CCFF28",
+   "VocIngestionStack/IngestorRoleAppReviewsIosDefaultPolicyE42F69FC",
+   "VocIngestionStack/IngestorRoleGithubIssuesDefaultPolicy187978D2",
+   "VocIngestionStack/IngestorRoleS3ImportDefaultPolicy8BA8C0FA",
+   "VocIngestionStack/IngestorRoleSyntheticReviewsDefaultPolicy9E76F039",
+   "VocIngestionStack/IngestorRoleWebReviewsDefaultPolicyFFB27F1B",
```

The failure is the test's own expectation, shown above.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/app-exact-grants.test.ts > exact grants over the app > no identity policy grants a version's tagging, by name or by wildcard (D1, 7.594.00) 17ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ lib/app-exact-grants.test.ts > exact grants over the app > no identity policy grants a version's tagging, by name or by wildcard (D1, 7.594.00) 15ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
 ✓ lib/app-exact-grants.test.ts > exact grants over the app > no identity policy grants a version's tagging, by name or by wildcard (D1, 7.594.00) 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

## Reasons

- **Tests the item.** No identity policy grants a version's tagging, by name or by wildcard (D1, 7.594.00).
- **Real path.** The data explorer's role (and every grantPut holder) could tag a version, past least privilege.
- **Not a tautology.** The expected actions, resources and statements are literals of the test, read from the
  synthesized CloudFormation template, not values the code under test computed.
- **Fails on the break.** With the break (exact grants keep s3:PutObjectVersionTagging, which grantPut carries), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 739adfa8 at ab80989d4d0395ad4675c7ef541dc4a7164ec3b7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 23:01 split of 7.613.00's records at ab80989d4 (the CDK synth support moved).
