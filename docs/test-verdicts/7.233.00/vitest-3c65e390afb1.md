---
item: 7.233.00
test: voc-datalake/lambda/stream/src/lib/workspace-keys.test.ts::workspace keys (LOCKSTEP with lambda/shared/ws_repo.py and its deployment-wide twins) > builds every case of schemas/stream-read-keys-cases.json, the one the Python builders are held to
digest: 8ce3e1bd930ed596ec24b6a099c8b7662fe3b111aed368ba394fd7813d362a78
verdict: ACCEPT
evaluator: voc-eval/141
author: voc-mp-d/author
sha: 4554281b7
tree: 384e63114e3e9f45438a7bcb01c8819bb9ca853c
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/lib/workspace-keys.test.ts -t '^workspace keys \(LOCKSTEP with lambda\/shared\/ws_repo\.py and its deployment-wide twins\) > builds every case of schemas\/stream-read-keys-cases\.json, the one the Python builders are held to$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `schemas` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4554281b7, the carry's base.

## Break

A deployment key's name and value are joined with ':'.

```diff
diff --git a/voc-datalake/lambda/stream/src/lib/workspace-keys.ts b/voc-datalake/lambda/stream/src/lib/workspace-keys.ts
--- a/voc-datalake/lambda/stream/src/lib/workspace-keys.ts
+++ b/voc-datalake/lambda/stream/src/lib/workspace-keys.ts
@@ -28,7 +28,7 @@
 function partition(workspace: string | undefined, name: string, value: string): string {
   if (workspace !== undefined) return workspaceKey(workspace, name, value);
   if (value === '') throw new ValidationError(EMPTY_KEY_PART);
-  return `${name}#${value}`;
+  return `${name}:${value}`;
 }
 
 /** gsi1 (by date): `DATE#{yyyy-mm-dd}`, or `WS#{ws}#DATE#…`. */
```

## Red

```
     × builds every case of schemas/stream-read-keys-cases.json, the one the Python builders are held to 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/lib/workspace-keys.test.ts > workspace keys (LOCKSTEP with lambda/shared/ws_repo.py and its deployment-wide twins) > builds every case of schemas/stream-read-keys-cases.json, the one the Python builders are held to
AssertionError: expected [ [ 'DATE:2026-12-01', …(2) ], …(1) ] to strictly equal [ [ 'DATE#2026-12-01', …(2) ], …(1) ]
- Expected
+ Received
-     "DATE#2026-12-01",
-     "FEEDBACK#0123456789abcdef0123456789abcdef",
-     "SOURCE_RUN#s3_import",
+     "DATE:2026-12-01",
+     "FEEDBACK:0123456789abcdef0123456789abcdef",
+     "SOURCE_RUN:s3_import",
 ❯ src/lib/workspace-keys.test.ts:42:9
```

The failure is the test's own expectation, shown above.

## Green

After `workspace-keys.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/lib/workspace-keys.test.ts > workspace keys (LOCKSTEP with lambda/shared/ws_repo.py and its deployment-wide twins) > builds every case of schemas/stream-read-keys-cases.json, the one the Python builders are held to 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/lib/workspace-keys.test.ts > workspace keys (LOCKSTEP with lambda/shared/ws_repo.py and its deployment-wide twins) > builds every case of schemas/stream-read-keys-cases.json, the one the Python builders are held to 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/lib/workspace-keys.test.ts > workspace keys (LOCKSTEP with lambda/shared/ws_repo.py and its deployment-wide twins) > builds every case of schemas/stream-read-keys-cases.json, the one the Python builders are held to 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Builds every case of schemas/stream-read-keys-cases.json, the one the Python builders are held to.
- **Real path.** The real tools (`search_feedback`, `get_source_run`), `readWorkspaceOf` and the read scopes, the chat run (`runAssistant` over a parsed Lambda event) and the plan step (`runPlanStep`), the date scan, the by-id lookup, `readSourceRun` and the key builders; only the DynamoDB client, the domain API, Bedrock and the membership read are fakes that answer as they do.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a deployment key's name and value are joined with ':'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
