---
item: 7.276.00
test: voc-datalake/frontend/src/assistant/approvals/ParticipantCards.test.tsx::add_participants card > reports a non-administrator’s outcome as how many are on the list now, never who was already there
digest: cd29453c1fe41de921d3c787388afaffed00494dd2eca6851fc6876bd327fcdb
verdict: ACCEPT
evaluator: voc-eval/194
author: voc-mp-e/author
sha: 33fa45225
tree: 74215924c91b5914d12e400c0c39b8ec2464a23f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A non-administrator's participants add is read and shown as how many went ahead, never who was already a person or already on the list: the wire normalizer reads `{accepted, rejected}`, the assistant's add card says how many are on the list now, and the page's notice says only that count with each refused address; an administrator's added, already and new counts are shown as before.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/assistant/approvals/ParticipantCards.test.tsx -t '^add_participants card > reports a non-administrator’s outcome as how many are on the list now, never who was already there$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 33fa45225, the carry's base.

## Break

The card reports a non-administrator's count as people added to the list.

```diff
diff --git a/voc-datalake/frontend/src/assistant/approvals/participantExecutors.ts b/voc-datalake/frontend/src/assistant/approvals/participantExecutors.ts
--- a/voc-datalake/frontend/src/assistant/approvals/participantExecutors.ts
+++ b/voc-datalake/frontend/src/assistant/approvals/participantExecutors.ts
@@ -46,8 +46,7 @@
 /** What went ahead: an administrator's added / already / created, or anyone else's count (the email probes). */
 function outcomeText(result: AddMembersResult): string {
   if ('accepted' in result) {
-    return `${String(result.accepted)} on the list now (whether each was already a person or already on the list is `
-      + 'for an administrator to see), '
+    return `${String(result.accepted)} added, 0 already on the list, `
   }
   return `${String(result.added)} added, ${String(result.already)} already on the list, `
     + `${String(result.created)} newly created, `
```

## Red

```
     × reports a non-administrator’s outcome as how many are on the list now, never who was already there 133ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/assistant/approvals/ParticipantCards.test.tsx > add_participants card > reports a non-administrator’s outcome as how many are on the list now, never who was already there
AssertionError: expected { status: 'executed', …(2) } to strictly equal { status: 'executed', …(2) }
- Expected
+ Received
-   "summary": "Sent 2 people to participant list lst_0123456789abcdef: 1 on the list now (whether each was already a person or already on the list is for an administrator to see), 1 rejected. Not added: ben@acme.example (external_not_allowed). Repeated rows dropped (same address): 1.",
+   "summary": "Sent 2 people to participant list lst_0123456789abcdef: 1 added, 0 already on the list, 1 rejected. Not added: ben@acme.example (external_not_allowed). Repeated rows dropped (same address): 1.",
 ❯ src/assistant/approvals/ParticipantCards.test.tsx:156:34
```

The failure is the test's own expectation, shown above.

## Green

After `participantExecutors.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/approvals/ParticipantCards.test.tsx > add_participants card > reports a non-administrator’s outcome as how many are on the list now, never who was already there 130ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/assistant/approvals/ParticipantCards.test.tsx > add_participants card > reports a non-administrator’s outcome as how many are on the list now, never who was already there 137ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
 ✓ src/assistant/approvals/ParticipantCards.test.tsx > add_participants card > reports a non-administrator’s outcome as how many are on the list now, never who was already there 135ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** Reports a non-administrator’s outcome as how many are on the list now, never who was already there.
- **Real path.** The real wire normalizer (`api/participantsSchema.ts`), the assistant's add executor and the page's AddResultNotice, rendered with the suite's test providers, the server's answer given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the card reports a non-administrator's count as people added to the list), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
