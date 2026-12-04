---
item: 7.276.00
test: voc-datalake/frontend/src/pages/Participants/AddResultNotice.test.tsx::AddResultNotice > says only how many are on the list now for anyone else, with each refused address
digest: 8f4722d85a5a1752f79f7bbb71bc637fe2c6b5fd0e3bdbd28ca1bb23759eddb2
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Participants/AddResultNotice.test.tsx -t '^AddResultNotice > says only how many are on the list now for anyone else, with each refused address$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 33fa45225, the carry's base.

## Break

The notice shows the administrator's added / already / created for anyone.

```diff
diff --git a/voc-datalake/frontend/src/pages/Participants/AddResultNotice.tsx b/voc-datalake/frontend/src/pages/Participants/AddResultNotice.tsx
--- a/voc-datalake/frontend/src/pages/Participants/AddResultNotice.tsx
+++ b/voc-datalake/frontend/src/pages/Participants/AddResultNotice.tsx
@@ -10,7 +10,7 @@
 
 export default function AddResultNotice({ result }: Readonly<{ result: AddMembersResult }>) {
   const { t } = useTranslation('participants')
-  const outcome = 'accepted' in result
+  const outcome = false
     ? t('lists.addAccepted', { accepted: result.accepted })
     : t('lists.addResult', { added: result.added, already: result.already, created: result.created })
   return (
```

## Red

```
     × says only how many are on the list now for anyone else, with each refused address 72ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/pages/Participants/AddResultNotice.test.tsx > AddResultNotice > says only how many are on the list now for anyone else, with each refused address
Error: expect(element).toHaveTextContent()
Expected element to have text content:
Received:
 ❯ src/pages/Participants/AddResultNotice.test.tsx:19:20
```

The failure is the test's own expectation, shown above.

## Green

After `AddResultNotice.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Participants/AddResultNotice.test.tsx > AddResultNotice > says only how many are on the list now for anyone else, with each refused address 80ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/pages/Participants/AddResultNotice.test.tsx > AddResultNotice > says only how many are on the list now for anyone else, with each refused address 81ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/pages/Participants/AddResultNotice.test.tsx > AddResultNotice > says only how many are on the list now for anyone else, with each refused address 81ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Says only how many are on the list now for anyone else, with each refused address.
- **Real path.** The real wire normalizer (`api/participantsSchema.ts`), the assistant's add executor and the page's AddResultNotice, rendered with the suite's test providers, the server's answer given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the notice shows the administrator's added / already / created for anyone), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
