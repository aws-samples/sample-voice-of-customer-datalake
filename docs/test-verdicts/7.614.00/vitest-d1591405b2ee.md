---
item: 7.614.00
test: voc-datalake/frontend/src/api/engineeringRegistryApi.test.ts::the Registry's answers > read the models held back for the account's data retention with why (7.614.00), none when missing or off shape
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/engineeringRegistryApi.test.ts -t '^the Registry'"'"'s answers > read the models held back for the account'"'"'s data retention with why \(7\.614\.00\), none when missing or off shape$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The held models are read as none.

```diff
diff --git a/voc-datalake/frontend/src/api/engineeringRegistryApi.ts b/voc-datalake/frontend/src/api/engineeringRegistryApi.ts
--- a/voc-datalake/frontend/src/api/engineeringRegistryApi.ts
+++ b/voc-datalake/frontend/src/api/engineeringRegistryApi.ts
@@ -244,7 +244,7 @@
   const record = isRecord(raw) ? raw : {}
   return {
     card: card.data, versions: parseEach(CardSchema, record.versions), bedrockEnabled: names.parse(record.bedrock_enabled),
-    bedrockRefused: refusals.parse(record.bedrock_refused),
+    bedrockRefused: refusals.parse(undefined), // voc-eval break
     fableRetentionMode: retentionMode.parse(record.fable_retention_mode),
     kiroCreditPrice: creditPrice.parse(record.kiro_credit_price_usd),
   }
```

## Red

```
     × read the models held back for the account's data retention with why (7.614.00), none when missing or off shape 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 9 skipped (10)
 FAIL  src/api/engineeringRegistryApi.test.ts > the Registry's answers > read the models held back for the account's data retention with why (7.614.00), none when missing or off shape
AssertionError: expected {} to strictly equal { …(1) }
- Expected
+ Received
- {
-   "global.anthropic.claude-fable-5-2": "Fable needs this account's Bedrock data retention set to aws_review (Agent orchestration → Automations → Set up or Change setup… → Before it can run), or choose another model; recorded as inherit at the last deploy.",
- }
+ {}
 ❯ src/api/engineeringRegistryApi.test.ts:42:8
```

## Green

After `engineeringRegistryApi.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/api/engineeringRegistryApi.test.ts > the Registry's answers > read the models held back for the account's data retention with why (7.614.00), none when missing or off shape 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/api/engineeringRegistryApi.test.ts > the Registry's answers > read the models held back for the account's data retention with why (7.614.00), none when missing or off shape 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

```
 ✓ src/api/engineeringRegistryApi.test.ts > the Registry's answers > read the models held back for the account's data retention with why (7.614.00), none when missing or off shape 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 9 skipped (10)
```

## Reasons

- **Tests the item.** Read the models held back for the account's data retention with why (7.614.00), none when missing or off shape.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the held models are read as none), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
