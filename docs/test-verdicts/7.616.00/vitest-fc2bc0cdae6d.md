---
item: 7.616.00
test: voc-datalake/frontend/src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx::a session's model fallback > reads a turn or a continuation that is not a whole number as no fallback, never as turn 0
digest: 35ac32ca0b1460ebe349c42e5e8c6ee030f3d3442d05dbe0b86ae2104c250fdd
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx -t '^a session'"'"'s model fallback > reads a turn or a continuation that is not a whole number as no fallback, never as turn 0$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

A fallback's turn need not be a whole number.

```diff
diff --git a/voc-datalake/frontend/src/api/engineeringRunsApi.ts b/voc-datalake/frontend/src/api/engineeringRunsApi.ts
--- a/voc-datalake/frontend/src/api/engineeringRunsApi.ts
+++ b/voc-datalake/frontend/src/api/engineeringRunsApi.ts
@@ -57,7 +57,7 @@
  *  continuation that is not a whole number, makes it null. */
 const ModelFallbackSchema = z.object({
   from: z.string().min(1), to: z.string().min(1), why: z.enum(['refusal', 'retention_mode']),
-  turn: z.number().int().nonnegative(), continuation: z.number().int().nonnegative(),
+  turn: z.number(), continuation: z.number().int().nonnegative(), // voc-eval break
 }).nullable().catch(null)
 export type AgentModelFallback = NonNullable<z.output<typeof ModelFallbackSchema>>
```

## Red

```
     × reads a turn or a continuation that is not a whole number as no fallback, never as turn 0 37ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
 FAIL  src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx > a session's model fallback > reads a turn or a continuation that is not a whole number as no fallback, never as turn 0
AssertionError: expected [ { …(5) }, null, { …(5) }, null ] to strictly equal [ null, null, null, null ]
- Expected
+ Received
-   null,
-   null,
+   {
+     "continuation": 0,
+     "from": "global.anthropic.claude-fable-5-2",
+     "to": "global.anthropic.claude-opus-5-5",
+     "turn": 2.5,
+     "why": "refusal",
+   },
+   {
+     "continuation": 0,
+     "from": "global.anthropic.claude-fable-5-2",
+     "to": "global.anthropic.claude-opus-5-5",
+     "turn": -1,
+     "why": "refusal",
+   },
 ❯ src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx:126:66
```

## Green

After `engineeringRunsApi.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx > a session's model fallback > reads a turn or a continuation that is not a whole number as no fallback, never as turn 0 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx > a session's model fallback > reads a turn or a continuation that is not a whole number as no fallback, never as turn 0 20ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx > a session's model fallback > reads a turn or a continuation that is not a whole number as no fallback, never as turn 0 16ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **Tests the item.** Reads a turn or a continuation that is not a whole number as no fallback, never as turn 0.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a fallback's turn need not be a whole number), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
