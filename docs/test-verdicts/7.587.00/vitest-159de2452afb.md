---
item: 7.587.00
test: voc-datalake/lambda/stream/src/voice/store.test.ts::voice store: the session row > asks the activating update for the row's scratch prefix, today's place for a row written before it named one
digest: aa723540502c0ae99ed7900176fc0c046bc2afa6a13d465836b12b596de20998
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's "Fix it first" (08:51 UTC 12-13; voc-mp-h's S2 found the gap, tenet 6 and D8): a workspace's voice session kept its evidence and transcript parts under the deployment's scratch/voice/<ses…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/voice/store.test.ts -t '^voice store: the session row > asks the activating update for the row'"'"'s scratch prefix, today'"'"'s place for a row written before it named one$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/lambda/stream` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

Activate overwrites the row's prefix with the deployment's place instead of keeping the one the row names.

```diff
diff --git a/voc-datalake/lambda/stream/src/voice/store.ts b/voc-datalake/lambda/stream/src/voice/store.ts
--- a/voc-datalake/lambda/stream/src/voice/store.ts
+++ b/voc-datalake/lambda/stream/src/voice/store.ts
@@ -169,7 +169,7 @@
       // written before it named one: no read of its own.
       const attributes = await answeredOrNull({
         ...session(sessionId),
-        UpdateExpression: 'SET #status = :live, connected_at = :now, evidence_prefix = if_not_exists(evidence_prefix, :legacy)',
+        UpdateExpression: 'SET #status = :live, connected_at = :now, evidence_prefix = :legacy', // voc-eval break
         ConditionExpression: '#status = :minted AND connect_by >= :epoch',
         ExpressionAttributeNames: { '#status': 'status' },
         ExpressionAttributeValues: {
```

## Red

```
     × asks the activating update for the row's scratch prefix, today's place for a row written before it named one 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/voice/store.test.ts > voice store: the session row > asks the activating update for the row's scratch prefix, today's place for a row written before it named one
AssertionError: expected "vi.fn()" to be called once with arguments: [ { TableName: 'voc-projects', …(6) } ]
Received:
-     "UpdateExpression": "SET #status = :live, connected_at = :now, evidence_prefix = if_not_exists(evidence_prefix, :legacy)",
+     "UpdateExpression": "SET #status = :live, connected_at = :now, evidence_prefix = :legacy",
 ❯ src/voice/store.test.ts:35:24
```

The failure is the test's own expectation, shown above.

## Green

After `store.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/voice/store.test.ts > voice store: the session row > asks the activating update for the row's scratch prefix, today's place for a row written before it named one 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/voice/store.test.ts > voice store: the session row > asks the activating update for the row's scratch prefix, today's place for a row written before it named one 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/voice/store.test.ts > voice store: the session row > asks the activating update for the row's scratch prefix, today's place for a row written before it named one 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Asks the activating update for the row's scratch prefix, today's place for a row written before it named one.
- **Real path.** A workspace session's transcript parts go to the deployment's scratch, outside ws/{ws}/, where the workspace's delete never reaches them.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (activate overwrites the row's prefix with the deployment's place instead of keeping the one the row names), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
