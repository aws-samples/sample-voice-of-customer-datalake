---
item: 7.616.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/engineering-run.test.ts::get_engineering_run > says whether an agent's session went on with another model and why, live or ended (7.616.00)
digest: 85bcf4a29fb9342c11e08e0263dd73efcdd155f8d0cf6a1c0c1a28f56162c5e0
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/engineering-run.test.ts -t '^get_engineering_run > says whether an agent'"'"'s session went on with another model and why, live or ended \(7\.616\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

An ended agent drops its fallback in the assistant's read.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/engineering-run.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/engineering-run.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/engineering-run.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/engineering-run.ts
@@ -35,7 +35,7 @@
 ] as const;
 /** (7.616.00) An ended agent keeps its model fallback (`{from, to, why, turn, continuation}`): it says why its session
  *  used two models. */
-const ENDED_FIELDS = ['agent', 'role', 'task_id', 'status', 'model_fallback'] as const;
+const ENDED_FIELDS = ['agent', 'role', 'task_id', 'status'] as const;
 const TASK_FIELDS = ['task_id', 'title', 'state', 'attempt'] as const;
 const RESULT_BUDGET = 20_000;
```

## Red

```
     × says whether an agent's session went on with another model and why, live or ended (7.616.00) 10ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
 FAIL  src/assistant/tools/server/engineering-run.test.ts > get_engineering_run > says whether an agent's session went on with another model and why, live or ended (7.616.00)
AssertionError: expected [ [ 'fixer-3', { …(5) } ], …(2) ] to strictly equal [ [ 'fixer-3', { …(5) } ], …(2) ]
- Expected
+ Received
-     {
-       "continuation": 0,
-       "from": "global.anthropic.claude-fable-5-2",
-       "to": "global.anthropic.claude-opus-5-5",
-       "turn": 4,
-       "why": "refusal",
-     },
+     undefined,
 ❯ src/assistant/tools/server/engineering-run.test.ts:73:78
```

## Green

After `engineering-run.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/assistant/tools/server/engineering-run.test.ts > get_engineering_run > says whether an agent's session went on with another model and why, live or ended (7.616.00) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/assistant/tools/server/engineering-run.test.ts > get_engineering_run > says whether an agent's session went on with another model and why, live or ended (7.616.00) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/assistant/tools/server/engineering-run.test.ts > get_engineering_run > says whether an agent's session went on with another model and why, live or ended (7.616.00) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

## Reasons

- **Tests the item.** Says whether an agent's session went on with another model and why, live or ended (7.616.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (an ended agent drops its fallback in the assistant's read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
