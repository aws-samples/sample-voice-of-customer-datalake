---
item: 7.569.00
test: voc-datalake/frontend/src/workspace/sharedUntilSwitched.test.ts::a refusal's sentence > is the server's own when it is one of the five: the moved sentence, though the app has not learnt the move
digest: aefaae9605f7542c41197a846aa403a5372437a69c77242658752d3fa5c72d82
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: b9d92a780
tree: ed61c83016b772862198cd7fb51afa997b4d374f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice E, the web app (docs/multi-workspace.md (e4), "E, owed").

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/workspace/sharedUntilSwitched.test.ts -t '^a refusal'"'"'s sentence > is the server'"'"'s own when it is one of the five: the moved sentence, though the app has not learnt the move$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

The sentence lookup uses the refusal's code instead of the server's sentence, so a known server sentence is never used and the web app's own state decides. (the break proven for its .each template at train 53; this case is one of its cases)

```diff
diff --git a/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts b/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
--- a/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
+++ b/voc-datalake/frontend/src/workspace/sharedUntilSwitched.ts
@@ -154,7 +154,7 @@
 export function sharedUntilSwitchedMessage(error: unknown): string | null {
   const code = apiErrorCode(error)
   if (code !== SHARED_IN_EVERY_WORKSPACE_CODE && code !== SHARED_UNTIL_SWITCHED_CODE) return null
-  const named = SERVER_REFUSAL_SENTENCES[serverReason(error) ?? '']
+  const named = SERVER_REFUSAL_SENTENCES[code ?? ''] // voc-eval break
   if (named !== undefined) return i18n.t(named, { ns: 'common' })
   return sharedUntilSwitchedText(code === SHARED_IN_EVERY_WORKSPACE_CODE)
 }
```

## Red

```
     × is the server's own when it is one of the five: the moved sentence, though the app has not learnt the move 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/workspace/sharedUntilSwitched.test.ts > a refusal's sentence > is the server's own when it is one of the five: the moved sentence, though the app has not learnt the move
AssertionError: expected 'People and agents are shared across t…' to be 'Projects, people and agents are share…' // Object.is equality
Expected: "Projects, people and agents are shared across the deployment until workspaces are switched on: do this in the default workspace."
Received: "People and agents are shared across the deployment until workspaces are switched on: do this outside a workspace."
 ❯ src/workspace/sharedUntilSwitched.test.ts:63:84
```

The failure is the test's own expectation, shown above.

## Green

After `sharedUntilSwitched.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/workspace/sharedUntilSwitched.test.ts > a refusal's sentence > is the server's own when it is one of the five: the moved sentence, though the app has not learnt the move 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/workspace/sharedUntilSwitched.test.ts > a refusal's sentence > is the server's own when it is one of the five: the moved sentence, though the app has not learnt the move 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/workspace/sharedUntilSwitched.test.ts > a refusal's sentence > is the server's own when it is one of the five: the moved sentence, though the app has not learnt the move 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Is the server's own when it is one of the five: the moved sentence, though the app has not learnt the move.
- **Real path.** The real sharedUntilSwitchedMessage, ApiError and the English catalog; nothing is stubbed.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the sentence lookup uses the refusal's code instead of the server's sentence, so a known server sentence is never used and the web app's own state decides. (the break proven for its .each template at train 53; this case is one of its cases)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
