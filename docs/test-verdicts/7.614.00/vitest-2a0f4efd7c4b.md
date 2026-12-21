---
item: 7.614.00
test: voc-datalake/lib/stacks/engineering-fable-retention.test.ts::the Bedrock data retention resource > says in docs/deployment.md the very sentence the deploy output says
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
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/engineering-fable-retention.test.ts -t '^the Bedrock data retention resource > says in docs\/deployment\.md the very sentence the deploy output says$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The deploy sentence no longer says it never lowers the setting.

```diff
diff --git a/voc-datalake/lib/stacks/engineering-fable-retention.ts b/voc-datalake/lib/stacks/engineering-fable-retention.ts
--- a/voc-datalake/lib/stacks/engineering-fable-retention.ts
+++ b/voc-datalake/lib/stacks/engineering-fable-retention.ts
@@ -97,7 +97,7 @@
 export const FABLE_RETENTION_SENTENCE = 'This deployment sets Amazon Bedrock\'s data retention in <region> to '
   + 'aws_review for the whole account, which lets AWS review prompts and responses for abuse and keep Claude Fable '
   + '5.2\'s request data (its inputs and outputs) within AWS for up to 30 days, so that Fable 5.2 can run. It also '
-  + 'accepts Fable 5.2\'s model agreement. It never lowers the setting and leaves it as it is on removal. To leave the '
+  + 'accepts Fable 5.2\'s model agreement. It leaves it as it is on removal. To leave the '
   + 'account\'s setting alone, deploy with -c engineeringFableRetention=false (Fable is then refused by name unless '
   + 'the account is already set).';
```

## Red

```
     × says in docs/deployment.md the very sentence the deploy output says 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > says in docs/deployment.md the very sentence the deploy output says
AssertionError: expected '# Deployment Guide\n\nThis guide is f…' to contain 'This deployment sets Amazon Bedrock\'…'
- Expected
+ Received
- This deployment sets Amazon Bedrock's data retention in <region> to aws_review for the whole account, which lets AWS review prompts and responses for abuse and keep Claude Fable 5.2's request data (its inputs and outputs) within AWS for up to 30 days, so that Fable 5.2 can run. It also accepts Fab
+ # Deployment Guide
+ This guide is for the person who deploys and runs the VoC Data Lake in an AWS account. It covers the
+ prerequisites, Bedrock model access, the five CDK stacks and their deploy options, production data
+ protection, the frontend deployment, diagnostics, and troubleshooting.
+ ## Prerequisites
+ - **AWS CLI** configured with credentials for the target account
+ - **Node.js** 26 (26.13 or later, below 27) and npm (root `package.json` `engines`; CI runs 26.13.1, pinned in `.nvmrc`
+   and `.node-version`; the Node Lambdas run `nodejs26.x`, whose patch level Lambda picks)
+ - **Python** 3.12+ for the local lint and tests (the Lambdas run Python 3.15, which CI tests on through
+   `.python-version`; their code and layers are built in containers)
+ - **Docker or Finch** for the Lambda layers and CDK asset bundling
+ ## Project Structure
+ ```
+ sample-voice-of-customer-datalake/
+ ├── package.json              # Root scripts (shortcuts)
+ ├── voc-datalake/
+ │   ├── package.json          # CDK infrastructure
+ │   ├── bin/voc-datalake.ts   # CDK app entry point
+ │   ├── lib/stacks/           # CDK stack definitions
+ │   ├── lambda/               # Python Lambdas; lambda/stream is the TypeScript AI assistant
+ │   ├── plugins/              # Data source plugins
+ │   └── frontend/
+ │       ├── package.json      # React frontend
+ │       └── scripts/deploy.sh # Frontend deployment script
+ ```
+ ## Quick Start
+ From the project root:
+ ```bash
+ # Install the Node dependencies (root, CDK, frontend), and the AI assistant Lambda's
+ npm run install:all
+ npm install --prefix voc-datalake/lambda/stream
```

## Green

After `engineering-fable-retention.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > says in docs/deployment.md the very sentence the deploy output says 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > says in docs/deployment.md the very sentence the deploy output says 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/engineering-fable-retention.test.ts > the Bedrock data retention resource > says in docs/deployment.md the very sentence the deploy output says 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Says in docs/deployment.md the very sentence the deploy output says.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the deploy sentence no longer says it never lowers the setting), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
