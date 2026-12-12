---
item: 7.569.00
test: voc-datalake/frontend/src/pages/Settings/SourceCard.circuit.test.tsx::SourceCard circuit breaker notice > after the move, an enable that closed no breaker keeps the notice and reads the status again
digest: dbd117671ce4af5b4be956acd78e4b98fad8660118bb57f357732fc37a4ec567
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/SourceCard.circuit.test.tsx -t '^SourceCard circuit breaker notice > after the move, an enable that closed no breaker keeps the notice and reads the status again$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

An enable that closed no breaker the card shows no longer reads the status again (only one that answered a circuit does). (the break proven for its .each template at train 53; this case is one of its cases)

```diff
diff --git a/voc-datalake/frontend/src/pages/Settings/useSourceSchedule.ts b/voc-datalake/frontend/src/pages/Settings/useSourceSchedule.ts
--- a/voc-datalake/frontend/src/pages/Settings/useSourceSchedule.ts
+++ b/voc-datalake/frontend/src/pages/Settings/useSourceSchedule.ts
@@ -79,7 +79,7 @@
       // than shown closed.
       const shownCircuit = next && !inWorkspace ? response.circuit : undefined
       patchOwn(shownCircuit === undefined ? { enabled: response.enabled } : { enabled: response.enabled, circuit: shownCircuit })
-      if (next && shownCircuit === undefined) void queryClient.invalidateQueries({ queryKey: statusKey })
+      if (next && shownCircuit !== undefined) void queryClient.invalidateQueries({ queryKey: statusKey }) // voc-eval break
     } catch {
       // The toggle stays where it was; the card shows the server's last answer.
     } finally {
```

## Red

```
     × after the move, an enable that closed no breaker keeps the notice and reads the status again 5136ms
 Test Files  1 failed (1)
      Tests  1 failed | 12 skipped (13)
 FAIL  src/pages/Settings/SourceCard.circuit.test.tsx > SourceCard circuit breaker notice > after the move, an enable that closed no breaker keeps the notice and reads the status again
AssertionError: expected "vi.fn()" to be called 2 times, but got 1 times
                Last error: HTTPError: 429 Too Many Requests
      HTTPError: 429 Too Many Requests
 ❯ src/pages/Settings/SourceCard.circuit.test.tsx:183:56
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

The failure is the test's own expectation, shown above.

## Green

After `useSourceSchedule.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Settings/SourceCard.circuit.test.tsx > SourceCard circuit breaker notice > after the move, an enable that closed no breaker keeps the notice and reads the status again 133ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/pages/Settings/SourceCard.circuit.test.tsx > SourceCard circuit breaker notice > after the move, an enable that closed no breaker keeps the notice and reads the status again 137ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/pages/Settings/SourceCard.circuit.test.tsx > SourceCard circuit breaker notice > after the move, an enable that closed no breaker keeps the notice and reads the status again 138ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

## Reasons

- **Tests the item.** After the move, an enable that closed no breaker keeps the notice and reads the status again.
- **Real path.** The real SourceCard and useSourceSchedule run on a real QueryClient; api.getSourcesStatus and api.enableSource are stand-ins.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an enable that closed no breaker the card shows no longer reads the status again (only one that answered a circuit does). (the break proven for its .each template at train 53; this case is one of its cases)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
