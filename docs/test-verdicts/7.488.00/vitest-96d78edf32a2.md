---
item: 7.488.00
test: voc-datalake/lib/stacks/radar-exa-parameter.test.ts::voc-radar-api > is told the workspaces' prefix and the key it encrypts with
digest: 5c4ff8290761a35b6e0451dcf5e9e102e992c1713cdf132cbe7df6b614ddc883
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 07e3d7e4e
tree: dac327d677bc536736b42a70f0c6da6edd83d7b7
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/radar-exa-parameter.test.ts -t '^voc-radar-api > is told the workspaces'"'"' prefix and the key it encrypts with$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the
root of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e), nothing else unstaged. The
author's tree was not edited.

## Break

The Radar API is told the prefix but not the customer-managed key it encrypts a workspace key with. In the scratch tree:

```diff
--- a/voc-datalake/lib/utils/workspace-secrets.ts
+++ b/voc-datalake/lib/utils/workspace-secrets.ts
@@ -1,1 +1,1 @@
-  role.addToPolicy(keyThroughSsm(stack, kmsKey, ['kms:Encrypt'], [exa]));
-  // No cdk-nag acknowledgement: the name has no `*` (only the workspace id's `?`), so IAM5 reports none.
-  return { ...workspaceParameterEnv(prefixedBasePath), [WORKSPACE_PARAMETER_KEY_ENV]: kmsKey.keyArn };
+  role.addToPolicy(keyThroughSsm(stack, kmsKey, ['kms:Encrypt'], [exa]));
+  // No cdk-nag acknowledgement: the name has no `*` (only the workspace id's `?`), so IAM5 reports none.
+  return workspaceParameterEnv(prefixedBasePath);
```

## Red

```
   → expected undefined to be defined
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > is told the workspaces' prefix and the key it encrypts with
AssertionError: expected undefined to be defined
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > is told the workspaces' prefix and the key it encrypts with 5ms
Test Files  1 passed (1)
Tests  1 passed | 11 skipped (12)
```

```
✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > is told the workspaces' prefix and the key it encrypts with 6ms
Test Files  1 passed (1)
Tests  1 passed | 11 skipped (12)
```

```
✓ lib/stacks/radar-exa-parameter.test.ts > voc-radar-api > is told the workspaces' prefix and the key it encrypts with 4ms
Test Files  1 passed (1)
Tests  1 passed | 11 skipped (12)
```

## Reasons

- **tests_item**: voc-radar-api has WORKSPACE_PARAMETER_PREFIX /voc/ws (/b-voc/ws prefixed) and WORKSPACE_PARAMETER_KEY_ARN.
- **real_path**: the item's own code (`lib/utils/workspace-secrets.ts`), in the CDK app's own synth, each function's role and environment read from the template.
- **fails_on_break**: with the break above, the test is red at its own `expect` (Red).
- **not_tautology**: the expected values are the test's literals, not values the code under test computed.
- **stable_3x**: three green runs, each alone. No clock, network or sleep.
- **runs_in_gate**: an `it` of a `describe` in its suite's vitest files, with no skip.
