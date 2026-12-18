---
item: 7.614.00
test: voc-datalake/frontend/src/api/engineeringRegistryApi.test.ts::the Registry's answers > read the recorded data retention mode (7.614.00), unknown when missing or off shape
digest: 870f7c377dc904330cf291167fddbc800dee5df426d057a22b2fc8fd1c41db2f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 12f9613e8
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/engineeringRegistryApi.test.ts -t '^the Registry'"'"'s answers > read the recorded data retention mode \(7\.614\.00\), unknown when missing or off shape$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The recorded mode is read as unknown.

```diff
diff --git a/voc-datalake/frontend/src/api/engineeringRegistryApi.ts b/voc-datalake/frontend/src/api/engineeringRegistryApi.ts
--- a/voc-datalake/frontend/src/api/engineeringRegistryApi.ts
+++ b/voc-datalake/frontend/src/api/engineeringRegistryApi.ts
@@ -245,7 +245,7 @@
   return {
     card: card.data, versions: parseEach(CardSchema, record.versions), bedrockEnabled: names.parse(record.bedrock_enabled),
     bedrockRefused: refusals.parse(record.bedrock_refused),
-    fableRetentionMode: retentionMode.parse(record.fable_retention_mode),
+    fableRetentionMode: retentionMode.parse(undefined), // voc-eval break
     kiroCreditPrice: creditPrice.parse(record.kiro_credit_price_usd),
   }
 }
```

## Red

```
     × read the recorded data retention mode (7.614.00), unknown when missing or off shape 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
 FAIL  src/api/engineeringRegistryApi.test.ts > the Registry's answers > read the recorded data retention mode (7.614.00), unknown when missing or off shape
AssertionError: expected [ 'unknown', 'unknown', 'unknown' ] to strictly equal [ 'inherit', 'unknown', 'unknown' ]
- Expected
+ Received
-   "inherit",
+   "unknown",
 ❯ src/api/engineeringRegistryApi.test.ts:50:86
```

## Green

After `engineeringRegistryApi.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/api/engineeringRegistryApi.test.ts > the Registry's answers > read the recorded data retention mode (7.614.00), unknown when missing or off shape 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/api/engineeringRegistryApi.test.ts > the Registry's answers > read the recorded data retention mode (7.614.00), unknown when missing or off shape 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/api/engineeringRegistryApi.test.ts > the Registry's answers > read the recorded data retention mode (7.614.00), unknown when missing or off shape 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

## Reasons

- **Tests the item.** Read the recorded data retention mode (7.614.00), unknown when missing or off shape.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the recorded mode is read as unknown), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
