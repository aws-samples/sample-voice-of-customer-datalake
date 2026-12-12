---
item: 7.569.00
test: voc-datalake/frontend/src/pages/Settings/SourceCard.circuit.test.tsx::SourceCard circuit breaker notice > enabling the source also clears the notice (before the move: the answer carries the closed circuit)
digest: dbd117671ce4af5b4be956acd78e4b98fad8660118bb57f357732fc37a4ec567
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 76fb3cb56
tree: b9d891bcfc2265b575212a062d3686630a6b1c9c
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/SourceCard.circuit.test.tsx -t '^SourceCard circuit breaker notice > enabling the source also clears the notice \(before the move: the answer carries the closed circuit\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 76fb3cb56 (the `tree` above), nothing overlaid, recorded at 76fb3cb56.

## Break

An enable's closed circuit is never written back into the status, so the card keeps showing the tripped breaker (and, the circuit being answered, does not read the status again).

```diff
diff --git a/voc-datalake/frontend/src/pages/Settings/useSourceSchedule.ts b/voc-datalake/frontend/src/pages/Settings/useSourceSchedule.ts
--- a/voc-datalake/frontend/src/pages/Settings/useSourceSchedule.ts
+++ b/voc-datalake/frontend/src/pages/Settings/useSourceSchedule.ts
@@ -78,7 +78,7 @@
       // (`circuit_reset: false`, no `circuit`). Either way a breaker the answer did not close is read again rather
       // than shown closed.
       const shownCircuit = next && !inWorkspace ? response.circuit : undefined
-      patchOwn(shownCircuit === undefined ? { enabled: response.enabled } : { enabled: response.enabled, circuit: shownCircuit })
+      patchOwn({ enabled: response.enabled }) // voc-eval break
       if (next && shownCircuit === undefined) void queryClient.invalidateQueries({ queryKey: statusKey })
     } catch {
       // The toggle stays where it was; the card shows the server's last answer.
```

## Red

```
     × enabling the source also clears the notice (before the move: the answer carries the closed circuit) 5229ms
 Test Files  1 failed (1)
      Tests  1 failed | 12 skipped (13)
 FAIL  src/pages/Settings/SourceCard.circuit.test.tsx > SourceCard circuit breaker notice > enabling the source also clears the notice (before the move: the answer carries the closed circuit)
Error: expect(element).not.toBeInTheDocument()
expected document not to contain element, found <p
                Last error: HTTPError: 429 Too Many Requests
      HTTPError: 429 Too Many Requests
 ❯ src/pages/Settings/SourceCard.circuit.test.tsx:166:90
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

The failure is the test's own expectation, shown above.

## Green

After `useSourceSchedule.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Settings/SourceCard.circuit.test.tsx > SourceCard circuit breaker notice > enabling the source also clears the notice (before the move: the answer carries the closed circuit) 217ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/pages/Settings/SourceCard.circuit.test.tsx > SourceCard circuit breaker notice > enabling the source also clears the notice (before the move: the answer carries the closed circuit) 177ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

```
 ✓ src/pages/Settings/SourceCard.circuit.test.tsx > SourceCard circuit breaker notice > enabling the source also clears the notice (before the move: the answer carries the closed circuit) 157ms
 Test Files  1 passed (1)
      Tests  1 passed | 12 skipped (13)
```

## Reasons

- **Tests the item.** Enabling the source also clears the notice (before the move: the answer carries the closed circuit).
- **Real path.** The real SourceCard and useSourceSchedule run on a real QueryClient; api.getSourcesStatus and api.enableSource are stand-ins.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an enable's closed circuit is never written back into the status, so the card keeps showing the tripped breaker (and, the circuit being answered, does not read the status again)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
