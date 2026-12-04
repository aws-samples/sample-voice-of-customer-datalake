---
item: 7.276.00
test: voc-datalake/frontend/src/pages/Participants/AddResultNotice.test.tsx::AddResultNotice > says an administrator’s added, already and new counts
digest: ada5ffdece573bd3935113da763ef4828fbb14e8df8d0a4a580242ef442b530c
verdict: ACCEPT
evaluator: voc-eval/201
author: voc-mp-e/author
sha: 1f718b081
tree: 02093e812b8e8fe83dd9f6a400ba2cfea0885094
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Participants/AddResultNotice.test.tsx -t '^AddResultNotice > says an administrator’s added, already and new counts$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 33fa45225, the carry's base.

## Break

The administrator's notice says the added count as already there, and the already count as added.

```diff
diff --git a/voc-datalake/frontend/src/pages/Participants/AddResultNotice.tsx b/voc-datalake/frontend/src/pages/Participants/AddResultNotice.tsx
--- a/voc-datalake/frontend/src/pages/Participants/AddResultNotice.tsx
+++ b/voc-datalake/frontend/src/pages/Participants/AddResultNotice.tsx
@@ -12,7 +12,7 @@
   const { t } = useTranslation('participants')
   return (
     <div role="status" className="rounded-md border border-border bg-bg-accent p-2 text-xs text-text space-y-1">
-      <p>{t('lists.addResult', { added: result.added, already: result.already, created: result.created })}</p>
+      <p>{t('lists.addResult', { added: result.already, already: result.added, created: result.created })}</p>
       {result.rejected.length === 0 ? null : (
         <ul className="space-y-0.5 text-danger">
           {result.rejected.map((entry) => (
```

## Red

```
     × says an administrator’s added, already and new counts 86ms
 Test Files  1 failed (1)
      Tests  1 failed (1)
 FAIL  src/pages/Participants/AddResultNotice.test.tsx > AddResultNotice > says an administrator’s added, already and new counts
Error: expect(element).toHaveTextContent()
Expected element to have text content:
Received:
 ❯ src/pages/Participants/AddResultNotice.test.tsx:11:40
```

The failure is the test's own expectation, shown above.

## Green

After `AddResultNotice.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Participants/AddResultNotice.test.tsx > AddResultNotice > says an administrator’s added, already and new counts 85ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/pages/Participants/AddResultNotice.test.tsx > AddResultNotice > says an administrator’s added, already and new counts 82ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

```
 ✓ src/pages/Participants/AddResultNotice.test.tsx > AddResultNotice > says an administrator’s added, already and new counts 85ms
 Test Files  1 passed (1)
      Tests  1 passed | 0 skipped (1)
```

## Reasons

- **Tests the item.** Says an administrator’s added, already and new counts.
- **Real path.** The real wire normalizer (`api/participantsSchema.ts`), the assistant's add executor and the page's AddResultNotice, rendered with the suite's test providers, the server's answer given as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the administrator's notice says the added count as already there, and the already count as added), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
