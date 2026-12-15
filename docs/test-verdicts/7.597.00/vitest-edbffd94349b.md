---
item: 7.597.00
test: voc-datalake/lib/stacks/dlq-alarms.test.ts::the email intake queue's age alarm's queue (7.597.00): only when the inbox exists > names the intake queue by the stack's own name with -c inboundEmailDomain
digest: 647768cd21ce6241ab519e5a91b371fda9f12bb3296ec031e15b8ae6e31f245e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 2245904fa
tree: d96f0bc4e8a5d8a878c17bad9e3ba807f3cfbd9a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's follow-up 3 (12-14, "Yes, all four"): an alert on mail waiting too long in the email intake queue, so a consumer that no longer receives (M3's manual hold not resumed, a deleted mapping) i…

## Command

```bash
cd voc-datalake && bash ../scripts/pinned.sh npx vitest run --testTimeout 30000 --hookTimeout 30000 lib/stacks/dlq-alarms.test.ts -t '^the email intake queue'"'"'s age alarm'"'"'s queue \(7\.597\.00\): only when the inbox exists > names the intake queue by the stack'"'"'s own name with -c inboundEmailDomain$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose files were made equal to voc-lead's train 63 commit 2245904fa (tree d96f0bc4), the gate's own pinned command. The author's tree was not edited.

## Break

The alarm's intake queue is passed as the bare base name, not the stack's unique name. In the scratch tree:

```diff
--- a/voc-datalake/lib/stacks/dlq-alarms.ts
+++ b/voc-datalake/lib/stacks/dlq-alarms.ts
@@ -1,1 +1,1 @@
-      ...(inboundEmailConfig(stack.node)
-        ? { OPS_ALERTS_INTAKE_QUEUE: uniqueName(EMAIL_INTAKE_QUEUE_BASE_NAME) } : {}),
+      ...(inboundEmailConfig(stack.node)
+        ? { OPS_ALERTS_INTAKE_QUEUE: EMAIL_INTAKE_QUEUE_BASE_NAME } : {}), // voc-eval2 break
```

## Red

```
   → expected 'voc-email-intake' to be 'voc-email-intake-u' // Object.is equality
  - ESM syntax in a file loaded as CommonJS (vitest.config.ts:1:1). Use a `.mjs` extension or set `"type": "module"` in the closest package.json
 FAIL  lib/stacks/dlq-alarms.test.ts > the email intake queue's age alarm's queue (7.597.00): only when the inbox exists > names the intake queue by the stack's own name with -c inboundEmailDomain
AssertionError: expected 'voc-email-intake' to be 'voc-email-intake-u' // Object.is equality
Expected: "voc-email-intake-u"
Received: "voc-email-intake"
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
✓ lib/stacks/dlq-alarms.test.ts > the email intake queue's age alarm's queue (7.597.00): only when the inbox exists > names the intake queue by the stack's own name with -c inboundEmailDomain 623ms
Test Files  1 passed (1)
Tests  1 passed | 26 skipped (27)
```

```
✓ lib/stacks/dlq-alarms.test.ts > the email intake queue's age alarm's queue (7.597.00): only when the inbox exists > names the intake queue by the stack's own name with -c inboundEmailDomain 521ms
Test Files  1 passed (1)
Tests  1 passed | 26 skipped (27)
```

```
✓ lib/stacks/dlq-alarms.test.ts > the email intake queue's age alarm's queue (7.597.00): only when the inbox exists > names the intake queue by the stack's own name with -c inboundEmailDomain 502ms
Test Files  1 passed (1)
Tests  1 passed | 26 skipped (27)
```

## Reasons

- **tests_item**: the test pins one of the intake age alarm's rules, the one the break above breaks (the alarm's intake queue is passed as the bare base name, not the stack's unique name.).
- **real_path**: it drives the product's own code (dlq-alarms.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: expect(intakeQueueWith({ inboundEmailDomain: 'voc.example.com' })).toBe(`${EMAIL_INTAKE_QUEUE_BASE_NAME}-u`)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a vitest test the gate's own command runs, named by itself.
