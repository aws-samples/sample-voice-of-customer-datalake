---
item: 7.182.00
test: voc-datalake/lib/stacks/api-approver-names.test.ts::the approver names' grant on the agents API > lists the one pool's users and nothing else of Cognito, with the engineering module on
digest: 776a46af829aa448249c5ecafc8b5609cbaafed34ec673eac66b5ef679aa2a47
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-b/author
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

KB-1 P3: the knowledge routes' approver names come from the user pool at read time. With -c engineeringAgents=true the Agents API's role is granted `cognito-idp:ListUsers` alone, on the deployment's one user pool, and the pool is named to the Lambda as `APPROVER_NAMES_USER_POOL_ID`; nothing by default.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/api-approver-names.test.ts -t '^the approver names'"'"' grant on the agents API > lists the one pool'"'"'s users and nothing else of Cognito, with the engineering module on$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's tree (the `tree` above); re-recorded at 1af767042 on the five's landing tree (2b36955e): its file or a fixture it reads changed. The author's tree was not edited.

## Break

The Agents API no longer takes the approver names' grant (`grantApproverNames` not called; its environment empty).

```diff
diff --git a/voc-datalake/lib/stacks/api-assistant-lambdas.ts b/voc-datalake/lib/stacks/api-assistant-lambdas.ts
--- a/voc-datalake/lib/stacks/api-assistant-lambdas.ts
+++ b/voc-datalake/lib/stacks/api-assistant-lambdas.ts
@@ -206,7 +206,7 @@
   // A PRD's project, one of the deployment's own (7.80.00, api-engineering-prd-check.ts).
   const prdCheck = grantPrdProjectCheck(role, ctx.props.projectsTable);
   // Who approved a pack or decided a tenets version, by name (the KB-1 P3, api-approver-names.ts).
-  const approverNames = grantApproverNames(role, ctx.props.userPool);
+  const approverNames = {};
   return {
     ...readiness,
     ...prdCheck,
```

## Red

```
     × lists the one pool's users and nothing else of Cognito, with the engineering module on 1438ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/api-approver-names.test.ts > the approver names' grant on the agents API > lists the one pool's users and nothing else of Cognito, with the engineering module on
AssertionError: expected [] to strictly equal [ [ …(2) ] ]
- Expected
+ Received
- [
-   [
-     [
-       "cognito-idp:ListUsers",
-     ],
-     undefined,
-   ],
- ]
+ []
 ❯ lib/stacks/api-approver-names.test.ts:31:85
```

## Green

After the file was copied back and compared byte-identical:

```
✓ lib/stacks/api-approver-names.test.ts > the approver names' grant on the agents API > lists the one pool's users and nothing else of Cognito, with the engineering module on 1462ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
✓ lib/stacks/api-approver-names.test.ts > the approver names' grant on the agents API > lists the one pool's users and nothing else of Cognito, with the engineering module on 1425ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
✓ lib/stacks/api-approver-names.test.ts > the approver names' grant on the agents API > lists the one pool's users and nothing else of Cognito, with the engineering module on 1466ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Lists the one pool's users and nothing else of Cognito, with the engineering module on.
- **Real path.** The real API stack synthesized by the suite's helper (`buildApiStack({ engineeringAgents: true })`) and read with CDK's template assertions.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the Agents API no longer takes the approver names' grant (`grantApproverNames` not called; its environment empty)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval2/1 on tree 6d50bd37 at 3a35cad73 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c), for its own evaluator, whose session was unreachable: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
