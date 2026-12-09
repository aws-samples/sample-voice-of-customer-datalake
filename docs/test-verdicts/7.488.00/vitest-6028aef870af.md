---
item: 7.488.00
test: voc-datalake/lib/stacks/radar-exa-parameter.test.ts::voc-radar-api > may put, delete and read exactly the deployment's parameter and a workspace's own, nothing else
digest: b7968fb9916dd619cdba4b83371aa6e1291315b4b7b1a167f68641a48b489b5c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's own Radar Exa key (the owner's decision of 2026-12-08, option B, with A as the stopgap): each
workspace's admins store and remove its own key, only its scans use it, and the migration copies the deployment's key
into `default`'s. Before this release a workspace kept no key (its key routes answered 409) and its scans never used
Exa.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/radar-exa-parameter.test.ts -t '^voc-radar-api > may put, delete and read exactly the deployment'"'"'s parameter and a workspace'"'"'s own, nothing else$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) The Radar API gets no DeleteParameter on a workspace's own key. In the scratch tree:

```diff
diff --git a/voc-datalake/lib/utils/workspace-secrets.ts b/voc-datalake/lib/utils/workspace-secrets.ts
index d0d74cb63..06ec8b456 100644
--- a/voc-datalake/lib/utils/workspace-secrets.ts
+++ b/voc-datalake/lib/utils/workspace-secrets.ts
@@ -155,7 +155,7 @@ export function grantWorkspaceRadarExaKey(
 ): Record<string, string> {
   const exa = credentialsArn(stack, prefixedBasePath, RADAR_EXA_PARAMETER);
   role.addToPolicy(new iam.PolicyStatement({
-    actions: ['ssm:GetParameter', 'ssm:PutParameter', 'ssm:DeleteParameter'], resources: [exa],
+    actions: ['ssm:GetParameter', 'ssm:PutParameter'], resources: [exa],
   }));
   role.addToPolicy(keyThroughSsm(stack, kmsKey, ['kms:Encrypt'], [exa]));
   // No cdk-nag acknowledgement: the name has no `*` (only the workspace id's `?`), so IAM5 reports none.
```

## Red

The recorded break replayed on this tree:

```
 × lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > may put, delete and read exactly the deployment's parameter and a workspace's own, nothing else 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > may put, delete and read exactly the deployment's parameter and a workspace's own, nothing else
AssertionError: expected [ …(2) ] to strictly equal [ …(2) ]
- Expected
+ Received
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > may put, delete and read exactly the deployment's parameter and a workspace's own, nothing else 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > may put, delete and read exactly the deployment's parameter and a workspace's own, nothing else 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > may put, delete and read exactly the deployment's parameter and a workspace's own, nothing else 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **tests_item**: RadarLambdaRole's SSM statements: Delete/Get/Put on the deployment's parameter and on a workspace's own.
- **real_path**: the item's own code (`lib/utils/workspace-secrets.ts`), in the CDK app's own synth, each function's role and environment read from the template.
- **fails_on_break**: with the break above, the test is red at its own `expect` (Red).
- **not_tautology**: the expected values are the test's literals, not values the code under test computed.
- **stable_3x**: three green runs, each alone. No clock, network or sleep.
- **runs_in_gate**: an `it` of a `describe` in its suite's vitest files, with no skip.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test unchanged, its Break refitted (the same changed lines); taken for voc-eval2 (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
