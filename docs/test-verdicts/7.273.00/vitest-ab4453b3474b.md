---
item: 7.273.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/plan-slips.test.ts::the catalogue and plan guidance slips of 7.269.00 > (3) shows each write tool’s step with the pack the plan validator accepts it in, and lists no card-only write
digest: ad69bbdce9a8ac249c8bbbf27ce3244f0b95440131a92ffd03b75888a97e25c8
verdict: ACCEPT
evaluator: voc-eval/191
author: voc-mp-c/author
sha: da712ce10
tree: bfe5df6dcd81114f8175da00e486367d91dc5cb4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The system prompt tells the model to say a read the service failed, quoting it, even when the work goes on; the plan catalogue writes each write's step with its pack and kind, lists no card-only write and shows one complete import with its source_run wait; the guidance titles each import for its kind of source and writes the routing lookups as plan_lookup calls; the eval runner reads an approved plan's answer the same way whether a case lists it or not.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/plan-slips.test.ts -t '^the catalogue and plan guidance slips of 7\.269\.00 > \(3\) shows each write tool’s step with the pack the plan validator accepts it in, and lists no card-only write$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at da712ce10, the carry's base.

## Break

A write's step form names no pack (nor its kind).

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
@@ -79,7 +79,7 @@
  */
 function callOf(tool: AssistantToolDefinition): string {
   const call = `{tool: "${tool.name}", args: ${argumentsOf(tool)}}`;
-  return tool.kind === 'server' ? `call: plan_lookup ${call}` : `step: {pack: "${tool.pack}", kind: "write", write: ${call}}`;
+  return tool.kind === 'server' ? `call: plan_lookup ${call}` : `step: {write: ${call}}`;
 }
 
 function catalogueLine(tool: AssistantToolDefinition): string {
```

## Red

```
     × (3) shows each write tool’s step with the pack the plan validator accepts it in, and lists no card-only write 9ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/assistant/tools/server/plan-slips.test.ts > the catalogue and plan guidance slips of 7.269.00 > (3) shows each write tool’s step with the pack the plan validator accepts it in, and lists no card-only write
AssertionError: expected { some: false, refused: [], …(2) } to strictly equal { some: true, refused: [], …(2) }
- Expected
+ Received
-   "project": "core",
+   "project": undefined,
-   "some": true,
+   "some": false,
 ❯ src/assistant/tools/server/plan-slips.test.ts:34:8
```

The failure is the test's own expectation, shown above.

## Green

After `plan.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/plan-slips.test.ts > the catalogue and plan guidance slips of 7.269.00 > (3) shows each write tool’s step with the pack the plan validator accepts it in, and lists no card-only write 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/tools/server/plan-slips.test.ts > the catalogue and plan guidance slips of 7.269.00 > (3) shows each write tool’s step with the pack the plan validator accepts it in, and lists no card-only write 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/tools/server/plan-slips.test.ts > the catalogue and plan guidance slips of 7.269.00 > (3) shows each write tool’s step with the pack the plan validator accepts it in, and lists no card-only write 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** (3) shows each write tool’s step with the pack the plan validator accepts it in, and lists no card-only write.
- **Real path.** The real system prompt builder, plan catalogue (`tools/server/plan.ts`) and plan validator, tool guidance and the eval runner over the suite's fake model and account; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a write's step form names no pack (nor its kind)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
