---
item: 7.488.00
test: voc-datalake/lib/stacks/radar-exa-parameter.test.ts::voc-radar-scan > may only read exactly the deployment's parameter and a workspace's own
digest: 25ee54d8bd55d01b4c3320e355cae3baaff11b871e2e2c05523f19d6348f142e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/radar-exa-parameter.test.ts -t '^voc-radar-scan > may only read exactly the deployment'"'"'s parameter and a workspace'"'"'s own$'
```

Each run below is this command with `--reporter=verbose` appended (it prints each test's line; nothing else of the run changes).

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) The scan may read every credentials parameter of a workspace, not only its Exa key. In the scratch tree:

```diff
diff --git a/voc-datalake/lib/utils/workspace-secrets.ts b/voc-datalake/lib/utils/workspace-secrets.ts
index d0d74cb63..298d81472 100644
--- a/voc-datalake/lib/utils/workspace-secrets.ts
+++ b/voc-datalake/lib/utils/workspace-secrets.ts
@@ -170,5 +170,5 @@ export function grantWorkspaceRadarExaKey(
 export function grantWorkspaceRadarExaKeyRead(
   stack: cdk.Stack, role: iam.IRole, prefixedBasePath: string, kmsKey: kms.IKey,
 ): Record<string, string> {
-  return grantWorkspaceParameterRead(stack, role, prefixedBasePath, kmsKey, [RADAR_EXA_PARAMETER]);
+  return grantWorkspaceParameterRead(stack, role, prefixedBasePath, kmsKey, ['*']);
 }
```

## Red

The recorded break replayed on this tree:

```
 × lib/stacks/radar-exa-parameter.test.ts > voc-radar-scan > may only read exactly the deployment's parameter and a workspace's own 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  lib/stacks/radar-exa-parameter.test.ts > voc-radar-scan > may only read exactly the deployment's parameter and a workspace's own
AssertionError: expected '{"Fn::Join":["",["arn:",{"Ref":"AWS::…' to match /:parameter\/voc\/ws\/ws_\?{26}\/c…/voc\
- Expected:
+ Received:
```

## Green

Three runs after restoring (byte-equal), one at a time.

```
 ✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-scan > may only read exactly the deployment's parameter and a workspace's own 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-scan > may only read exactly the deployment's parameter and a workspace's own 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-scan > may only read exactly the deployment's parameter and a workspace's own 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **tests_item**: The scan role's SSM statements are GetParameter on the deployment's parameter and on credentials/_radar_exa.
- **real_path**: the item's own code (`lib/utils/workspace-secrets.ts`), in the CDK app's own synth, each function's role and environment read from the template.
- **fails_on_break**: with the break above, the test is red at its own `expect` (Red).
- **not_tautology**: the expected values are the test's literals, not values the code under test computed.
- **stable_3x**: three green runs, each alone. No clock, network or sleep.
- **runs_in_gate**: an `it` of a `describe` in its suite's vitest files, with no skip.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change moved the digest; the test unchanged, its Break refitted (the same changed lines); taken for voc-eval2 (voc-lead's 19:0x: train 37's moved entries are voc-eval3's). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Command, Red and Green above are this run's.
