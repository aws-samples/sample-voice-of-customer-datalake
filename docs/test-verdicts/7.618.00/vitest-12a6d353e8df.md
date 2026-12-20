---
item: 7.618.00
test: voc-datalake/lambda/stream/src/assistant/plan/plan-personas.test.ts::a direct generate_document call > keeps the flag in a plan step's arguments, which propose_plan approved
digest: 6d74cd5e1b0f24e0bb61eeaea5791a496f2fa48293cab789c72b158f0456ab63
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 0e0dec2a1
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/plan-personas.test.ts -t '^a direct generate_document call > keeps the flag in a plan step'"'"'s arguments, which propose_plan approved$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A plan step's arguments lose the flag too: the direct call's drop is applied to every parse.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/client/define.ts b/voc-datalake/lambda/stream/src/assistant/tools/client/define.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/client/define.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/client/define.ts
@@ -91,7 +91,7 @@
     kind: 'client',
     name: config.name,
     pack: config.pack,
-    argsSchema: config.schema,
+    argsSchema: config.direct === undefined ? config.schema : config.schema.transform(config.direct), // voc-eval break
     risk: DESTRUCTIVE_CLIENT_TOOLS.includes(config.name) ? 'destructive' : 'write',
     spec: toolSpec(config.name, config.description + APPROVAL_NOTE, config.properties, config.required),
     validate(input, ctx): ClientToolValidation {
```

## Red

```
     × keeps the flag in a plan step's arguments, which propose_plan approved 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 16 skipped (17)
 FAIL  src/assistant/plan/plan-personas.test.ts > a direct generate_document call > keeps the flag in a plan step's arguments, which propose_plan approved
AssertionError: expected { project_id: 'p1', …(3) } to match object { all_personas: true }
- Expected
+ Received
-   "all_personas": true,
+   "doc_type": "prfaq",
+   "feature_idea": "I",
+   "project_id": "p1",
+   "title": "T",
 ❯ src/assistant/plan/plan-personas.test.ts:143:60
```

## Green

After `define.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/plan/plan-personas.test.ts > a direct generate_document call > keeps the flag in a plan step's arguments, which propose_plan approved 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > a direct generate_document call > keeps the flag in a plan step's arguments, which propose_plan approved 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

```
 ✓ src/assistant/plan/plan-personas.test.ts > a direct generate_document call > keeps the flag in a plan step's arguments, which propose_plan approved 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 16 skipped (17)
```

## Reasons

- **Tests the item.** Keeps the flag in a plan step's arguments, which propose_plan approved.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a plan step's arguments lose the flag too: the direct call's drop is applied to every parse), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.618.00's (voc-mp-d's follow-ups, 12-19 23:40 to 12-20 04:27) at 0e0dec2a1 with 7.618.00's tree.
