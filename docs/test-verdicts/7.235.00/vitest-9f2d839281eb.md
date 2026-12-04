---
item: 7.235.00
test: voc-datalake/frontend/src/pages/Participants/ParticipantsReadFailed.test.tsx::ParticipantsReadFailed > says a refused read is the administrators, with no retry
digest: d0f445d410b2fe96ffd1eddfbb8c73fb82f335012907f37482abbf32f2ab2105
verdict: ACCEPT
evaluator: voc-eval/208
author: voc-mp-b/author
sha: 8c628a660
tree: 98e55fcb20a621bb151551fb3f5bd5656bb1034c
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Participants/ParticipantsReadFailed.test.tsx -t '^ParticipantsReadFailed > says a refused read is the administrators, with no retry$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/frontend` and `lambda` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 1d3340636, the carry's base.

## Break

A refused read (403) shows the retry, not the notice.

```diff
diff --git a/voc-datalake/frontend/src/pages/Participants/ParticipantsReadFailed.tsx b/voc-datalake/frontend/src/pages/Participants/ParticipantsReadFailed.tsx
--- a/voc-datalake/frontend/src/pages/Participants/ParticipantsReadFailed.tsx
+++ b/voc-datalake/frontend/src/pages/Participants/ParticipantsReadFailed.tsx
@@ -22,7 +22,7 @@
   message: string
 }>) {
   const { t } = useTranslation('participants')
-  if (apiErrorStatus(error) === 403) {
+  if (apiErrorStatus(error) === 401) {
     return <Notice variant="banner" tone="warn" role="alert" icon={Lock} text={t('errors.adminOnly')} />
   }
   return <LoadFailed onRetry={onRetry} retrying={retrying} message={message} />
```

## Red

```
     × says a refused read is the administrators, with no retry 108ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/pages/Participants/ParticipantsReadFailed.test.tsx > ParticipantsReadFailed > says a refused read is the administrators, with no retry
Error: expect(element).toHaveTextContent()
Expected element to have text content:
Received:
 ❯ src/pages/Participants/ParticipantsReadFailed.test.tsx:20:39
```

The failure is the test's own expectation, shown above.

## Green

After `ParticipantsReadFailed.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Participants/ParticipantsReadFailed.test.tsx > ParticipantsReadFailed > says a refused read is the administrators, with no retry 73ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/pages/Participants/ParticipantsReadFailed.test.tsx > ParticipantsReadFailed > says a refused read is the administrators, with no retry 73ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/pages/Participants/ParticipantsReadFailed.test.tsx > ParticipantsReadFailed > says a refused read is the administrators, with no retry 74ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Says a refused read is the administrators, with no retry.
- **Real path.** The real `ParticipantsReadFailed` and `Layout` components with the app's own English strings and the real API error type; only the API client's answers are stubs.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a refused read (403) shows the retry, not the notice), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
