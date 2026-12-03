---
item: 7.246.00
test: voc-datalake/lambda/stream/src/assistant/plan/wait-rules.test.ts::agent_run waits > refuses a run id that is not a run_agent step’s output, literal or another tool’s
digest: e643678c6d00bfeafa03729059eacca04bd2ad3a2719ed4fe8e3cd2b226906fb
verdict: ACCEPT
evaluator: voc-eval/157
author: voc-mp-e/author
sha: 033be5937
tree: de2394c9448c1b662943976a0dcc5a92b72b6dd6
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/wait-rules.test.ts -t '^agent_run waits > refuses a run id that is not a run_agent step’s output, literal or another tool’s$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 033be5937, the carry's base.

## Break

(TS) An agent_run wait may wait for any write's run_id.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/wait-rules.ts b/voc-datalake/lambda/stream/src/assistant/plan/wait-rules.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/wait-rules.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/wait-rules.ts
@@ -23,7 +23,7 @@
   const match = REFERENCE_RE.exec(runId);
   const target = match?.[1] === undefined || match[2] !== 'run_id' ? undefined : byId.get(match[1]);
   if (target === undefined || ancestors.get(stepId)?.has(target.id) !== true) return undefined;
-  return target.kind === 'write' && target.write.tool === 'run_agent' ? target : undefined;
+  return target.kind === 'write' ? target : undefined;
 }
 
 /** The errors of `step` when it is an `agent_run` wait that breaks the rule (none for any other step). */
```

## Red

```
     × refuses a run id that is not a run_agent step’s output, literal or another tool’s 15ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/assistant/plan/wait-rules.test.ts > agent_run waits > refuses a run id that is not a run_agent step’s output, literal or another tool’s
AssertionError: expected [ { step: 's2', …(2) } ] to strictly equal [ { step: 's2', …(2) } ]
- Expected
+ Received
-     "field": "wait.run_id",
-     "message": "an agent_run wait must wait for the run_id of a run_agent step this one runs after",
+     "field": "wait.agent_id",
+     "message": "an agent_run wait must name the agent step s1 runs ()",
 ❯ src/assistant/plan/wait-rules.test.ts:55:67
     53|     const expected = [{ step: 's2', field: 'wait.run_id', message: 'an…
```

The failure is the test's own expectation, shown above.

## Green

After `wait-rules.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/wait-rules.test.ts > agent_run waits > refuses a run id that is not a run_agent step’s output, literal or another tool’s 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/assistant/plan/wait-rules.test.ts > agent_run waits > refuses a run id that is not a run_agent step’s output, literal or another tool’s 7ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/assistant/plan/wait-rules.test.ts > agent_run waits > refuses a run id that is not a run_agent step’s output, literal or another tool’s 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Refuses a run id that is not a run_agent step’s output, literal or another tool’s.
- **Real path.** The real plan schema rules (`shared/plan_schema.py`, `plan/wait-rules.ts`), the plan waits and the conductor's state over the suite's moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break ((TS) An agent_run wait may wait for any write's run_id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
