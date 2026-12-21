---
item: 7.624.00
test: voc-datalake/lib/stacks/ingestion-stack.test.ts::VocIngestionStack scheduled ingestion dead-letter queue > sizes the processing queue and its DLQ at the one limit the ingestors send to (7.624.00)
digest: 37b4648a0e2ae0d93b8865a3d565028c32d92ae30bce0e553bb76e596e69e9c7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: d66fc1a34
tree: 25887c961b6240a9060217009c6c052f3427e417
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two importer data-loss fixes: the web reviews ingestor keeps a later page's reviews when a page fails, and no ingestor's watermark moves before the reviews it covers are sent.

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/ingestion-stack.test.ts -t '^VocIngestionStack scheduled ingestion dead-letter queue > sizes the processing queue and its DLQ at the one limit the ingestors send to \(7\.624\.00\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The processing queue's dead-letter queue takes no message limit of its own, so it keeps the default, not the processing queue's.

```diff
diff --git a/voc-datalake/lib/stacks/ingestion-processing-queue.ts b/voc-datalake/lib/stacks/ingestion-processing-queue.ts
--- a/voc-datalake/lib/stacks/ingestion-processing-queue.ts
+++ b/voc-datalake/lib/stacks/ingestion-processing-queue.ts
@@ -38,7 +38,6 @@
     encryptionMasterKey: props.key,
     retentionPeriod: cdk.Duration.days(14),
     // (a message the processing queue took must fit here when it is redriven)
-    maxMessageSizeBytes: PROCESSING_QUEUE_MAX_MESSAGE_BYTES,
     removalPolicy: cdk.RemovalPolicy.DESTROY,
   });
   props.denyInsecureTransport(dlq);
```

## Red

```
     × sizes the processing queue and its DLQ at the one limit the ingestors send to (7.624.00) 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 32 skipped (33)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled ingestion dead-letter queue > sizes the processing queue and its DLQ at the one limit the ingestors send to (7.624.00)
AssertionError: expected [ 1048576, undefined ] to strictly equal [ 1048576, 1048576 ]
- Expected
+ Received
-   1048576,
+   undefined,
 ❯ lib/stacks/ingestion-stack.test.ts:188:19
```

## Green

After `ingestion-processing-queue.ts` was copied back and compared byte-identical, three runs:

```
 ✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled ingestion dead-letter queue > sizes the processing queue and its DLQ at the one limit the ingestors send to (7.624.00) 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled ingestion dead-letter queue > sizes the processing queue and its DLQ at the one limit the ingestors send to (7.624.00) 6ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

```
 ✓ lib/stacks/ingestion-stack.test.ts > VocIngestionStack scheduled ingestion dead-letter queue > sizes the processing queue and its DLQ at the one limit the ingestors send to (7.624.00) 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 32 skipped (33)
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
```

## Reasons

- **Tests the item.** Sizes the processing queue and its DLQ at the one limit the ingestors send to (7.624.00).
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the processing queue's dead-letter queue takes no message limit of its own, so it keeps the default, not the processing queue's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's part 3, the queue limit; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
