---
item: 7.235.00
test: voc-datalake/frontend/src/pages/Participants/ParticipantsReadFailed.test.tsx::ParticipantsReadFailed > offers a retry for any other failure
digest: 35c97886964de6aa9b7ec53e38ae55dc984304bdd36e3ee64fbb64ca490a297b
verdict: ACCEPT
evaluator: voc-eval/194
author: voc-mp-b/author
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

Only a deployment administrator reads the deployment's participants (the owner's privacy fix): each of the seven reads (lists, a list, people, a person, a project's people, asks, an ask) refuses anyone else, a workspace's member included, with a 403 that says why and reads nothing, and the gate stays after the flip; three writes (the project link, the person PUT, the list PUT) answer the stored rows to an administrator only; the web app shows a non-administrator why, never an empty list, and the nav hides Participants from them; the assistant's tool reports the refusal in the API's words.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Participants/ParticipantsReadFailed.test.tsx -t '^ParticipantsReadFailed > offers a retry for any other failure$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/frontend` and `lambda` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 1d3340636, the carry's base.

## Break

Every failure shows the refusal notice, never a retry.

```diff
diff --git a/voc-datalake/frontend/src/pages/Participants/ParticipantsReadFailed.tsx b/voc-datalake/frontend/src/pages/Participants/ParticipantsReadFailed.tsx
--- a/voc-datalake/frontend/src/pages/Participants/ParticipantsReadFailed.tsx
+++ b/voc-datalake/frontend/src/pages/Participants/ParticipantsReadFailed.tsx
@@ -25,5 +25,5 @@
   if (apiErrorStatus(error) === 403) {
     return <Notice variant="banner" tone="warn" role="alert" icon={Lock} text={t('errors.adminOnly')} />
   }
-  return <LoadFailed onRetry={onRetry} retrying={retrying} message={message} />
+  return <Notice variant="banner" tone="warn" role="alert" icon={Lock} text={t('errors.adminOnly')} />
 }
```

## Red

```
     × offers a retry for any other failure 74ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/pages/Participants/ParticipantsReadFailed.test.tsx > ParticipantsReadFailed > offers a retry for any other failure
Error: expect(element).toHaveTextContent()
Expected element to have text content:
Received:
 ❯ src/pages/Participants/ParticipantsReadFailed.test.tsx:28:39
```

The failure is the test's own expectation, shown above.

## Green

After `ParticipantsReadFailed.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Participants/ParticipantsReadFailed.test.tsx > ParticipantsReadFailed > offers a retry for any other failure 79ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/pages/Participants/ParticipantsReadFailed.test.tsx > ParticipantsReadFailed > offers a retry for any other failure 80ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/pages/Participants/ParticipantsReadFailed.test.tsx > ParticipantsReadFailed > offers a retry for any other failure 79ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Offers a retry for any other failure.
- **Real path.** The real `ParticipantsReadFailed` and `Layout` components with the app's own English strings and the real API error type; only the API client's answers are stubs.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (every failure shows the refusal notice, never a retry), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
