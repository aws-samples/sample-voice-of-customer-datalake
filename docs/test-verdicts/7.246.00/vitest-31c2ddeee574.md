---
item: 7.246.00
test: voc-datalake/frontend/src/assistant/approvals/previews/planWaitLabels.test.ts::the plan card’s wait labels > name every wait kind of the plan contract in every language
digest: 308648ee70b3f97d2fc8cb4dc1f7572bd45fb8534a442e9efca8b41c3b948305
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/assistant/approvals/previews/planWaitLabels.test.ts -t '^the plan card’s wait labels > name every wait kind of the plan contract in every language$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 033be5937, the carry's base.

## Break

The plan contract gains a wait kind the card has no label for.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/schema.ts b/voc-datalake/lambda/stream/src/assistant/plan/schema.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/schema.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/schema.ts
@@ -61,7 +61,7 @@
 export const SOURCE_ID_RE = /^[a-z0-9_]{1,64}$/;
 
 export const PLAN_STEP_KINDS = ['write', 'wait', 'think'] as const;
-export const PLAN_WAIT_KINDS = ['source_run', 'project_job', 'scraper_run', 'agent_run'] as const;
+export const PLAN_WAIT_KINDS = ['source_run', 'project_job', 'scraper_run', 'agent_run', 'job_run'] as const;
 
 export const PLAN_STEP_STATUSES = [
   'pending', 'running', 'waiting', 'done', 'failed', 'skipped', 'needs_approval', 'cancelled',
```

## Red

```
     × name every wait kind of the plan contract in every language 6ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
 FAIL  src/assistant/approvals/previews/planWaitLabels.test.ts > the plan card’s wait labels > name every wait kind of the plan contract in every language
AssertionError: expected [ 'de:job_run', 'en:job_run', …(7) ] to strictly equal []
- Expected
+ Received
- []
+ [
+   "de:job_run",
+   "en:job_run",
+   "es:job_run",
+   "fr:job_run",
+   "ja:job_run",
+   "ko:job_run",
+   "pl:job_run",
+   "pt:job_run",
+   "zh:job_run",
+ ]
 ❯ src/assistant/approvals/previews/planWaitLabels.test.ts:25:21
```

The failure is the test's own expectation, shown above.

## Green

After `schema.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/approvals/previews/planWaitLabels.test.ts > the plan card’s wait labels > name every wait kind of the plan contract in every language 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/assistant/approvals/previews/planWaitLabels.test.ts > the plan card’s wait labels > name every wait kind of the plan contract in every language 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/assistant/approvals/previews/planWaitLabels.test.ts > the plan card’s wait labels > name every wait kind of the plan contract in every language 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

## Reasons

- **Tests the item.** Name every wait kind of the plan contract in every language.
- **Real path.** The real plan schema rules (`shared/plan_schema.py`, `plan/wait-rules.ts`), the plan waits and the conductor's state over the suite's moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the plan contract gains a wait kind the card has no label for), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
