---
item: 7.182.00
test: voc-datalake/lib/stacks/api-approver-names.test.ts::the approver names' grant on the agents API > lists the one pool's users and nothing else of Cognito, with the engineering module on
digest: a6c77dcc21551320317e8d846508808be2ca671c1498aa993839e8f9b403f721
verdict: ACCEPT
evaluator: voc-eval/118
author: voc-mp-b/author
sha: 67dc27ecc
tree: eb0ffb2b045b3ed4891a68c4570a27e8539418ef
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

Every run below is this command, from a scratch tree whose `voc-datalake/lambda`, `lib`, `frontend/src` and its package files were made equal to voc-lead's staged carry (tree above, voc-mp-work; its node_modules installed from that lockfile), the three green runs with `--reporter=verbose` added. Since 7.162.01 the pinned command itself runs from voc-datalake, where the suite's assets resolve, with validate.sh's 30 s timeouts. voc-lead's tree was not edited. Recorded at b8936e74e, the carry's base on origin.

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
     × lists the one pool's users and nothing else of Cognito, with the engineering module on 2229ms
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
✓ lib/stacks/api-approver-names.test.ts > the approver names' grant on the agents API > lists the one pool's users and nothing else of Cognito, with the engineering module on 1374ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
✓ lib/stacks/api-approver-names.test.ts > the approver names' grant on the agents API > lists the one pool's users and nothing else of Cognito, with the engineering module on 1382ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
✓ lib/stacks/api-approver-names.test.ts > the approver names' grant on the agents API > lists the one pool's users and nothing else of Cognito, with the engineering module on 1358ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** With the engineering module on, the Agents API's role must hold exactly one Cognito statement, `cognito-idp:ListUsers` with no condition, on the deployment's user pool, and the Lambda must be told the pool.
- **Real path.** The real API stack synthesized by the suite's helper (`buildApiStack({ engineeringAgents: true })`) and read with CDK's template assertions.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the grant not taken, the role has no Cognito statement (line 31).
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/88 at voc-lead's carry of 7.158.00 as 7.182.00 (tree 3b498d62, at b8936e74e; the test file or one it imports moved, or the pinned command: the CDK suite's from voc-datalake since 7.162.01): the same break; the Command, Break, Red and Green above are this run's.
- **Judged again** by voc-eval/118 on voc-lead's carry of voc-mp-e's 2c58e9248 as 7.215.00 (tree eb0ffb2b, at 67dc27ecc): the suite's vitest.config.ts now starts its workers with --disable-wasm-trap-handler, which moved the digest; the test is unchanged. The same break; the Break, Red and Green above are this run's.
