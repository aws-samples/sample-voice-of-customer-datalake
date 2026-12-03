---
item: 7.246.00
test: voc-datalake/lambda/stream/src/assistant/plan/wait-rules.test.ts::agent_run waits > reports a run step naming no agent as the Python mirror does
digest: 16aefcd4d4b2cdd74b3d8fea7c0617542bfb3d6dcb7bd3156e154acad94fcd77
verdict: ACCEPT
evaluator: voc-eval/159
author: voc-mp-e/author
sha: 4f8698fd3
tree: 803fa8e8845aba09139fd1d553c0a14dfc71f7e0
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan can wait for an agent run it started: a run_agent step, then an agent_run wait on its run (the agent its run step runs, the run_id that step output, after it), checked alike in Python and TypeScript; the wait ends when the run completes, fails when it fails, is cancelled or a person stopped it, stays pending while it runs or waits for a person, and times out naming the run; a workspace plan's agent-run wait fails without a read; each agent run a plan started counts toward its jobs cap; the plan card labels the wait in every language.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/wait-rules.test.ts -t '^agent_run waits > reports a run step naming no agent as the Python mirror does$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 033be5937, the carry's base.

## Break

(TS) A run step naming no agent reports `undefined`.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/wait-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/wait-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/wait-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/wait-rules.ts
@@ -34,6 +34,6 @@
   if (run === undefined) return [{ step: step.id, field: 'wait.run_id', message: RUN_ID_MESSAGE }];
   const agent = run.write.args.agent_id;
   if (step.wait.agent_id === agent) return [];
-  const named = typeof agent === 'string' ? agent : '';
+  const named = String(agent);
   return [{ step: step.id, field: 'wait.agent_id', message: `an agent_run wait must name the agent step ${run.id} runs (${named})` }];
 }
```

## Red

```
     × reports a run step naming no agent as the Python mirror does 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/assistant/plan/wait-rules.test.ts > agent_run waits > reports a run step naming no agent as the Python mirror does
AssertionError: expected [ { step: 's2', …(2) } ] to strictly equal [ { step: 's2', …(2) } ]
- Expected
+ Received
-     "message": "an agent_run wait must name the agent step s1 runs ()",
+     "message": "an agent_run wait must name the agent step s1 runs (undefined)",
 ❯ src/assistant/plan/wait-rules.test.ts:53:31
```

The failure is the test's own expectation, shown above.

## Green

After `wait-rules.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/wait-rules.test.ts > agent_run waits > reports a run step naming no agent as the Python mirror does 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/assistant/plan/wait-rules.test.ts > agent_run waits > reports a run step naming no agent as the Python mirror does 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/assistant/plan/wait-rules.test.ts > agent_run waits > reports a run step naming no agent as the Python mirror does 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Reports a run step naming no agent as the Python mirror does.
- **Real path.** The real plan schema rules (`shared/plan_schema.py`, `plan/wait-rules.ts`), the plan waits and the conductor's state over the suite's moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break ((TS) A run step naming no agent reports `undefined`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
