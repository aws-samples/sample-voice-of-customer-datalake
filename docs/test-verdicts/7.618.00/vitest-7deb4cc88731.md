---
item: 7.618.00
test: voc-datalake/lib/app-deploy-flags-nag.test.ts::the app with a deployment's full flag set > synthesizes with no unacknowledged cdk-nag finding, and every managed policy holds exact grants
digest: e5b48a373fe43c8dd4384180e0669b5786b6c91328de1c1f895993aae82de260
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 0923098b372da84a7d58389cb9405161269d8ca7
tree: 85788b6af8da44e424d1cb9af43b37374cc0fc96
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/app-deploy-flags-nag.test.ts -t '^the app with a deployment'"'"'s full flag set > synthesizes with no unacknowledged cdk-nag finding, and every managed policy holds exact grants$'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

No aspect wraps the policies CDK creates after the exact grants ran: the delete role's overflow policy keeps the wildcards, and cdk-nag's AwsSolutions-IAM5 stops the synth (the b- deploy blocker). In the scratch tree:

```diff
--- a/voc-datalake/lib/utils/exact-grants.ts
+++ b/voc-datalake/lib/utils/exact-grants.ts
@@ -295,1 +295,1 @@
-  Aspects.of(scope).add({ visit: wrapIdentityPolicy }, { priority: AspectPriority.READONLY });
+  // (no aspect)
```

## Red

```
     × synthesizes with no unacknowledged cdk-nag finding, and every managed policy holds exact grants 6302ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  lib/app-deploy-flags-nag.test.ts > the app with a deployment's full flag set > synthesizes with no unacknowledged cdk-nag finding, and every managed policy holds exact grants
SynthFailure: app synth failed:
b-VocProcessingStack/WorkspaceDeleteWorker/DeleteRole/OverflowPolicy1/Resource aws-cdk-lib.aws_iam.CfnManagedPolicy
Acknowledge with 'AwsSolutions::AwsSolutions-IAM5[Action::kms:GenerateDataKey*]'
ERROR The IAM entity contains wildcard permissions and does not have a cdk-nag rule suppression with evidence for those permission. Metadata explaining the evidence (e.g. via supporting links) for wildcard permissions allows for transparency to operators. This is a granular rule that returns individual findings that can be suppressed with 'appliesTo'. The findings are in the format 'Action::<action>' for policy actions and 'Resource::<resource>' for resources. Example: appliesTo: ['Action::s3:*']. (AwsSolutions)
Acknowledge with 'AwsSolutions::AwsSolutions-IAM5[Action::kms:ReEncrypt*]'
```

The failure is the test's own claim: the app synthesis it runs threw (`SynthFailure`) on the cdk-nag findings shown above, which is how the spec fails on any unacknowledged finding.

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
 ✓ lib/app-deploy-flags-nag.test.ts > the app with a deployment's full flag set > synthesizes with no unacknowledged cdk-nag finding, and every managed policy holds exact grants 5698ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

```
 ✓ lib/app-deploy-flags-nag.test.ts > the app with a deployment's full flag set > synthesizes with no unacknowledged cdk-nag finding, and every managed policy holds exact grants 7781ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

```
 ✓ lib/app-deploy-flags-nag.test.ts > the app with a deployment's full flag set > synthesizes with no unacknowledged cdk-nag finding, and every managed policy holds exact grants 8394ms
 Test Files  1 passed (1)
      Tests  1 passed (1)
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (a deployment with the hard delete and the engineering workspace deploys: the exact grants reach the overflow)'s rules, the one the break above breaks (no aspect wraps the policies CDK creates after the exact grants ran: the delete role's overflow policy keeps the wildcards, and cdk-nag's AwsSolutions-IAM5 stops the synth (the b- deploy blocker)).
- **real_path**: it drives the product's own code (exact-grants.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 85788b6a at 0923098b372da84a7d58389cb9405161269d8ca7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
