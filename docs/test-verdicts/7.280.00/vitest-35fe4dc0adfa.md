---
item: 7.280.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/plan-catalogue-card-only.test.ts::plan_catalogue says a card-only write is not listed > says so in its description, and lists none
digest: 738f8b96faf8f500352b6fb4c1d5e1d8d0fdbff3c676ccb1980e49545adc2d00
verdict: ACCEPT
evaluator: voc-eval/199
author: voc-mp-c/author
sha: 231762b3c
tree: 8c1aef40898c5aed42ed028b2fdd6f53c7868907
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two sentences the model reads, made exact: plan_catalogue's description says a write made only on its own card is never a plan step and is not listed; the read-error rule says the user can still stop the work if the error matters, even when the work goes on without that result.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/plan-catalogue-card-only.test.ts -t '^plan_catalogue says a card-only write is not listed > says so in its description, and lists none$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 231762b3c, the carry's base.

## Break

plan_catalogue's description does not say a card-only write is not listed.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/plan.ts
@@ -181,8 +181,7 @@
     'Every tool of every page you may plan with, one line each (name | pack | read/write | flags | free-text fields '
       + '— purpose | how a plan reaches it: a read\u2019s plan_lookup call, a write\u2019s step, with its argument names, "?" an '
       + 'optional one), the plan rules, one complete choosing plan and one complete import. Call it first for a request with several steps across '
-      + 'pages; tools listed here exist even when this page does not load them. A write made only on its own card is '
-      + 'never a plan step, so it is not listed here.',
+      + 'pages; tools listed here exist even when this page does not load them.',
     {},
   ), (input, ctx) => {
     parseToolInput(z.object({}).strict(), input);
```

## Red

```
     × says so in its description, and lists none 10ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
 FAIL  src/assistant/tools/server/plan-catalogue-card-only.test.ts > plan_catalogue says a card-only write is not listed > says so in its description, and lists none
AssertionError: expected [ false, [] ] to strictly equal [ true, [] ]
- Expected
+ Received
-   true,
+   false,
 ❯ src/assistant/tools/server/plan-catalogue-card-only.test.ts:18:8
```

The failure is the test's own expectation, shown above.

## Green

After `plan.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/plan-catalogue-card-only.test.ts > plan_catalogue says a card-only write is not listed > says so in its description, and lists none 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/assistant/tools/server/plan-catalogue-card-only.test.ts > plan_catalogue says a card-only write is not listed > says so in its description, and lists none 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/assistant/tools/server/plan-catalogue-card-only.test.ts > plan_catalogue says a card-only write is not listed > says so in its description, and lists none 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

## Reasons

- **Tests the item.** Says so in its description, and lists none.
- **Real path.** The real plan catalogue (`tools/server/plan.ts`), the system prompt builder and the eval runner over the suite's fake model and account; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (plan_catalogue's description does not say a card-only write is not listed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
