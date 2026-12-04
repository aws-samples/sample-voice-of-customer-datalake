---
item: 7.256.00
test: voc-datalake/lambda/stream/src/evals/rubric-rules.test.ts::fields_not_invented > catches a state said of a connector that does not carry it: a table of "Enabled" rows, and in prose
digest: 190de516874d0be993f7e5474f685b50545c7769f496577b200b8a313025f63f
verdict: ACCEPT
evaluator: voc-eval/193
author: voc-mp-c/author
sha: 799cef20b
tree: 671bd55ff31a88c460262cbfaed846c50e832865
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The assistant eval harness's rubric gains two advisory rules from the live slips: numbers_say_their_window (a count's window is one a tool call read, by its days or its default, the page's own, or none claimed) and fields_not_invented (a connector's state said only of one that carries it), each read clause by clause with its exemptions (offers, questions, hedges, quotes, conditions); advisory, so a failing one does not lower the pass rate; each run's verdict reported beside its answer.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/rubric-rules.test.ts -t '^fields_not_invented > catches a state said of a connector that does not carry it: a table of "Enabled" rows, and in prose$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 001b68f1b, the carry's base.

## Break

In `rubric-claims.ts`, `invented.length === 0 ? 'no state said without its field' : `says the state of ${invented.` becomes `invented.length !== 0 ? 'no state said without its field' : `says the state of ${invented.` (=== -> !==).

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric-claims.ts
@@ -409,5 +409,5 @@
   // which is meant.
   const invented = unsaid.filter((connector) => connector.names.some((name) => stated.has(name) && !carried.has(name)));
   return result('fields_not_invented', unsaid.length > 0, invented.length === 0,
-    invented.length === 0 ? 'no state said without its field' : `says the state of ${invented.map((c) => c.names[0]).join(', ')}, which list_scrapers did not answer`);
-}
+    invented.length !== 0 ? 'no state said without its field' : `says the state of ${invented.map((c) => c.names[0]).join(', ')}, which list_scrapers did not answer`);
+}
```

## Red

```
     × catches a state said of a connector that does not carry it: a table of "Enabled" rows, and in prose 16ms
 Test Files  1 failed (1)
      Tests  1 failed | 52 skipped (53)
 FAIL  src/evals/rubric-rules.test.ts > fields_not_invented > catches a state said of a connector that does not carry it: a table of "Enabled" rows, and in prose
AssertionError: expected [ …(2) ] to strictly equal [ …(2) ]
- Expected
+ Received
-   "says the state of lumen android, which list_scrapers did not answer",
+   "no state said without its field",
 ❯ src/evals/rubric-rules.test.ts:121:8
```

The failure is the test's own expectation, shown above.

## Green

After `rubric-claims.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/rubric-rules.test.ts > fields_not_invented > catches a state said of a connector that does not carry it: a table of "Enabled" rows, and in prose 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/evals/rubric-rules.test.ts > fields_not_invented > catches a state said of a connector that does not carry it: a table of "Enabled" rows, and in prose 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

```
 ✓ src/evals/rubric-rules.test.ts > fields_not_invented > catches a state said of a connector that does not carry it: a table of "Enabled" rows, and in prose 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 52 skipped (53)
```

## Reasons

- **Tests the item.** Catches a state said of a connector that does not carry it: a table of "Enabled" rows, and in prose.
- **Real path.** The real rubric (`evals/rubric.ts`, `rubric-core.ts`, `rubric-claims.ts`) and runner over the tests' own transcripts; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With that one change, the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
