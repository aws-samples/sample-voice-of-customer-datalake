---
item: 7.569.00
test: voc-datalake/frontend/src/api/sourcesStatusSchema.test.ts::normalizeToggleSource (a source enabled or disabled, and the breaker an enable closed) > names no circuit after the move (circuit_reset: false, no circuit)
digest: 89f9dd3fa5d3411b4f5f6877b5b44579f7e1a90c2f40e388fcd74ee91a31c3a6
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/sourcesStatusSchema.test.ts -t '^normalizeToggleSource \(a source enabled or disabled, and the breaker an enable closed\) > names no circuit after the move \(circuit_reset: false, no circuit\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

An enable that names circuit_reset at all is read as having closed the breaker, so the moved answer (circuit_reset: false, no circuit) is given a closed circuit from the lenient schema's fallback. (a break of this case's own row)

```diff
diff --git a/voc-datalake/frontend/src/api/sourcesStatusSchema.ts b/voc-datalake/frontend/src/api/sourcesStatusSchema.ts
--- a/voc-datalake/frontend/src/api/sourcesStatusSchema.ts
+++ b/voc-datalake/frontend/src/api/sourcesStatusSchema.ts
@@ -103,7 +103,7 @@
   const answer = isRecord(raw) ? raw : {}
   // A circuit that is no object (null, a string) is not one the enable closed: never read as closed by the lenient
   // schema's fallback.
-  const reset = answer.circuit_reset !== false && isRecord(answer.circuit)
+  const reset = isRecord(answer.circuit) || (toggled.enabled && 'circuit_reset' in answer) // voc-eval break
   const base = { success: toggled.success, source: toggled.source, enabled: toggled.enabled,
     ...(toggled.message === undefined ? {} : { message: toggled.message }) }
   return reset ? { ...base, circuit: CircuitSchema.parse(answer.circuit) } : base
```

## Red

```
     × names no circuit after the move (circuit_reset: false, no circuit) 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 17 skipped (18)
 FAIL  src/api/sourcesStatusSchema.test.ts > normalizeToggleSource (a source enabled or disabled, and the breaker an enable closed) > names no circuit after the move (circuit_reset: false, no circuit)
AssertionError: expected { success: true, …(3) } to not have property "circuit"
- Expected:
+ Received:
 ❯ src/api/sourcesStatusSchema.test.ts:85:44
```

The failure is the test's own expectation, shown above.

## Green

After `sourcesStatusSchema.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/api/sourcesStatusSchema.test.ts > normalizeToggleSource (a source enabled or disabled, and the breaker an enable closed) > names no circuit after the move (circuit_reset: false, no circuit) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/api/sourcesStatusSchema.test.ts > normalizeToggleSource (a source enabled or disabled, and the breaker an enable closed) > names no circuit after the move (circuit_reset: false, no circuit) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/api/sourcesStatusSchema.test.ts > normalizeToggleSource (a source enabled or disabled, and the breaker an enable closed) > names no circuit after the move (circuit_reset: false, no circuit) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

## Reasons

- **Tests the item.** Names no circuit after the move (circuit_reset: false, no circuit).
- **Real path.** Drives the real normalizeToggleSource and its zod schemas (CircuitSchema's .catch supplies the closed circuit); no stand-ins.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an enable that names circuit_reset at all is read as having closed the breaker, so the moved answer (circuit_reset: false, no circuit) is given a closed circuit from the lenient schema's fallback. (a break of this case's own row)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
