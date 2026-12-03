---
item: 7.246.00
test: voc-datalake/frontend/src/assistant/approvals/previews/planWaitLabels.test.ts::the plan card’s wait labels > name every wait kind of the plan contract in every language
digest: f2a8445c204b4617267e7f0802711562b524573b6633d652d4318103c005a09a
verdict: ACCEPT
evaluator: voc-eval/159
author: voc-mp-e/author
sha: 4f8698fd3
tree: 0705a65def8d80265356c0a07c035b422df1b01f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan can wait for an agent run it started; the plan card labels every wait kind in every language (re-recorded on 7.248.00's carry: the locale files it imports gained part 3's strings).

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/assistant/approvals/previews/planWaitLabels.test.ts -t '^the plan card’s wait labels > name every wait kind of the plan contract in every language$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4f8698fd3, the carry's base.

## Break

The plan contract gains a wait kind the card has no label for.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/schema.ts b/voc-datalake/lambda/stream/src/assistant/plan/schema.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/schema.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/schema.ts
@@ -79,7 +79,7 @@
 export const CHOICE_OUTPUTS = ['choice', 'feature_idea', 'custom_instructions', 'reason'] as const;
 
 export const PLAN_STEP_KINDS = ['write', 'wait', 'think'] as const;
-export const PLAN_WAIT_KINDS = ['source_run', 'project_job', 'scraper_run', 'agent_run'] as const;
+export const PLAN_WAIT_KINDS = ['source_run', 'project_job', 'scraper_run', 'agent_run', 'job_run'] as const;
 
 export const PLAN_STEP_STATUSES = [
   'pending', 'running', 'waiting', 'done', 'failed', 'skipped', 'needs_approval', 'cancelled',
```

## Red

```
     × name every wait kind of the plan contract in every language 5ms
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
 ✓ src/assistant/approvals/previews/planWaitLabels.test.ts > the plan card’s wait labels > name every wait kind of the plan contract in every language 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/assistant/approvals/previews/planWaitLabels.test.ts > the plan card’s wait labels > name every wait kind of the plan contract in every language 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/assistant/approvals/previews/planWaitLabels.test.ts > the plan card’s wait labels > name every wait kind of the plan contract in every language 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

## Reasons

- **Tests the item.** Name every wait kind of the plan contract in every language.
- **Real path.** The real plan rules (`shared/plan_schema.py`, `plan/choice-rules.ts`), the choose step and think loop, the conductor over the suite's moto tables, and the real plan card and step result; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the plan contract gains a wait kind the card has no label for), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
