---
item: 7.245.00
test: voc-datalake/lambda/stream/src/assistant/plan/write-requests.test.ts::extractOutputs > takes source_platform from a connector save only, never from another write’s answer
digest: 1b4da18c92d03e0cd3f39f8260fa48d7d7dad1c2b28f41321b4ce583e4654649
verdict: ACCEPT
evaluator: voc-eval/156
author: voc-mp-e/author
sha: 5e5041841
tree: 63a6030d542aa472548ddee1f062d7fd1d9c4848
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan's create_app_connector step can output source_platform, the source the connector's reviews are stored under: the save route answers it (the app's name and platform, or a web target's minted source_id), computed as the ingest model stores it (control characters stripped before the name is normalised); a name no review could be stored under, or a blank one, is refused; the plan takes it from a connector save's answer only.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/plan/write-requests.test.ts -t '^extractOutputs > takes source_platform from a connector save only, never from another write’s answer$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 5e5041841, the carry's base.

## Break

Any write's answer gives `source_platform`, not only a connector save's.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/plan/write-requests.ts b/voc-datalake/lambda/stream/src/assistant/plan/write-requests.ts
--- a/voc-datalake/lambda/stream/src/assistant/plan/write-requests.ts
+++ b/voc-datalake/lambda/stream/src/assistant/plan/write-requests.ts
@@ -103,7 +103,7 @@
   const fromArgs: Record<string, string> = tool === 'create_scraper' && typeof args.id === 'string' ? { scraper_id: args.id } : {};
   // The source a saved connector's reviews are stored under (shared/source_platforms.py), for a later step's sources:
   // from a connector save only, so no other route's answer can name a job's feedback scope.
-  const platform = tool === 'create_app_connector' ? asOutput(body.source_platform) : undefined;
+  const platform = asOutput(body.source_platform);
   const fromConnector: Record<string, string> = platform === undefined ? {} : { source_platform: platform };
   return { ...Object.fromEntries(found), ...personaIds(body), ...fromArgs, ...fromConnector };
 }
```

## Red

```
     × takes source_platform from a connector save only, never from another write’s answer 13ms
 Test Files  1 failed (1)
      Tests  1 failed | 104 skipped (105)
 FAIL  src/assistant/plan/write-requests.test.ts > extractOutputs > takes source_platform from a connector save only, never from another write’s answer
AssertionError: expected { job_id: 'j1', …(1) } to strictly equal { job_id: 'j1' }
- Expected
+ Received
+   "source_platform": "Other_iOS",
 ❯ src/assistant/plan/write-requests.test.ts:144:112
```

The failure is the test's own expectation, shown above.

## Green

After `write-requests.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/plan/write-requests.test.ts > extractOutputs > takes source_platform from a connector save only, never from another write’s answer 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 104 skipped (105)
```

```
 ✓ src/assistant/plan/write-requests.test.ts > extractOutputs > takes source_platform from a connector save only, never from another write’s answer 5ms
 Test Files  1 passed (1)
      Tests  1 passed | 104 skipped (105)
```

```
 ✓ src/assistant/plan/write-requests.test.ts > extractOutputs > takes source_platform from a connector save only, never from another write’s answer 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 104 skipped (105)
```

## Reasons

- **Tests the item.** Takes source_platform from a connector save only, never from another write’s answer.
- **Real path.** The real `extractOutputs` over the save's answer as the route gives it; nothing mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (any write's answer gives `source_platform`, not only a connector save's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
