---
item: 7.233.00
test: voc-datalake/lambda/stream/src/assistant/runtime/run.read-scope.test.ts::the read scope a chat run hands its tools > is refused for a named workspace on a deployment with no session table
digest: 2c88c36d9ca22175181b0bb31bcf3c52b862b0cfb8c66cbfa09acddedd5eeae3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 83d086ada
tree: 6606b8aae2d6969e3ff57d543d529769d4f6592e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In a workspace the assistant's `search_feedback` and `get_source_run` read that workspace's own rows (`WS#{ws}#DATE#…`, `WS#{ws}#FEEDBACK#…`, `WS#{ws}#SOURCE_RUN#…`), only for a caller verified a member of it: in the chat the run's session owner, in a plan step the approver's membership checked when a read tool first asks. A named workspace nobody verified, a platform admin who is not a member too, is refused and reads nothing; with no workspace named the deployment's rows are read as before. The keys match shared/'s builders (one cases file for both runtimes), and the plan-step role's workspace read is one GetItem held to `WS#*` and pk, sk, role and status.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/run.read-scope.test.ts -t '^the read scope a chat run hands its tools > is refused for a named workspace on a deployment with no session table$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `schemas` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4554281b7, the carry's base.

## Break

A named workspace with no session owner reads the deployment's rows.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/read-scope.ts b/voc-datalake/lambda/stream/src/assistant/tools/read-scope.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/read-scope.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/read-scope.ts
@@ -61,7 +61,7 @@
 /** The chat's read scope, from the session owner its run resolved (undefined: none resolved). */
 export function readScopeForOwner(claims: CallerClaims, owner: SessionOwner | undefined): ReadScope {
   if (owner?.workspace !== undefined) return { kind: 'workspace', workspace: owner.workspace };
-  return namedWorkspace(claims) === '' ? DEPLOYMENT : REFUSED;
+  return DEPLOYMENT;
 }
 
 /** The run's scope: the given one (a lazy one resolved), or, with none set, refused when a workspace is named. */
```

## Red

```
     × is refused for a named workspace on a deployment with no session table 15ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/assistant/runtime/run.read-scope.test.ts > the read scope a chat run hands its tools > is refused for a named workspace on a deployment with no session table
AssertionError: expected [ { kind: 'deployment' } ] to strictly equal [ { kind: 'refused' } ]
- Expected
+ Received
-     "kind": "refused",
+     "kind": "deployment",
 ❯ src/assistant/runtime/run.read-scope.test.ts:47:58
```

## Green

After `read-scope.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/runtime/run.read-scope.test.ts > the read scope a chat run hands its tools > is refused for a named workspace on a deployment with no session table 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/runtime/run.read-scope.test.ts > the read scope a chat run hands its tools > is refused for a named workspace on a deployment with no session table 11ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/runtime/run.read-scope.test.ts > the read scope a chat run hands its tools > is refused for a named workspace on a deployment with no session table 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Is refused for a named workspace on a deployment with no session table.
- **Real path.** The real tools (`search_feedback`, `get_source_run`), `readWorkspaceOf` and the read scopes, the chat run (`runAssistant` over a parsed Lambda event) and the plan step (`runPlanStep`), the date scan, the by-id lookup, `readSourceRun` and the key builders; only the DynamoDB client, the domain API, Bedrock and the membership read are fakes that answer as they do.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a named workspace with no session owner reads the deployment's rows), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00's first commit (at 227b080bb, tree fac0c80e): train 7.614.00's first commit edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00's first commit (at 227b080bb, tree fac0c80e): train 7.614.00's first commit edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold. Recorded again at 83d086ada with voc-mp-d's 3a7aede7a and b94df5d6a in the tree (the e2e's shared signInAsMockCaller and the jscpd helpers moved its digest; both test-only, pre-judged GO): the same break.
