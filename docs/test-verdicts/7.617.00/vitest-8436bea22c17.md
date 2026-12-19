---
item: 7.617.00
test: voc-datalake/lambda/stream/src/assistant/plan/plan-personas.test.ts::withPlanPersonas > a document that sets all_personas itself keeps its own value
digest: 80da9396c5cbafc717666d92bb7e763c9497cef8e2577216d383884c9137e4fc
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/plan-personas.test.ts -t '^withPlanPersonas > a document that sets all_personas itself keeps its own value$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A document's own all_personas is overwritten.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts b/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/plan-personas.ts
@@ -40,7 +40,7 @@
 }
 
 function namesPersonas(args: Readonly<Record<string, unknown>>): boolean {
-  return (Array.isArray(args.persona_ids) && args.persona_ids.length > 0) || args.all_personas !== undefined;
+  return Array.isArray(args.persona_ids) && args.persona_ids.length > 0; // voc-eval break
 }
 
 /** `plan` (a validated, acyclic one) with `all_personas: true` on each document step after the personas of a
```

## Red

```
     × a document that sets all_personas itself keeps its own value 11ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/assistant/plan/plan-personas.test.ts > withPlanPersonas > a document that sets all_personas itself keeps its own value
AssertionError: expected true to be false // Object.is equality
- Expected
+ Received
- false
+ true
 ❯ src/assistant/plan/plan-personas.test.ts:81:62
```

## Green

After `plan-personas.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > a document that sets all_personas itself keeps its own value 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > a document that sets all_personas itself keeps its own value 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > withPlanPersonas > a document that sets all_personas itself keeps its own value 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** A document that sets all_personas itself keeps its own value.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a document's own all_personas is overwritten), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's O7, 12-19 14:31, with its 16:55 clone fix) at 243444ff4 with 7.617.00's tree.
