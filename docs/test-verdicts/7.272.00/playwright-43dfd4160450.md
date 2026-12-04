---
item: 7.272.00
test: voc-datalake/frontend/e2e/tests/assistant-workspace-plan.spec.ts::the owner's request in a workspace that shares the deployment's data > in Acme Outfitters the notice is always shown, and no card holds a refused write
digest: 9cd586d22787a5e322c310594e34dc7b9cdef0aa37855bc8bf9eab9f0fe59f9f
verdict: ACCEPT
evaluator: voc-eval/189
author: voc-lead-3h/b4wland
sha: f1af504ab
tree: 81fb3334cc67c1ac99a4e506a9988c65fb9bf488
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In a workspace that still shares the deployment's data, the owner's build request is refused before its card in the server's sentence, which the stream says itself as a notice, and any later card holds no refused write; outside a workspace it is one plan card. On the dev mock this spec shows the page drawing both answers; the stream's refusal itself is pinned at unit level and by the item's live check.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/assistant-workspace-plan.spec.ts -g '(^| )the owner'"'"'s request in a workspace that shares the deployment'"'"'s data in Acme Outfitters the notice is always shown, and no card holds a refused write$'
```

Run on the dev mock of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above),
through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and Vite for each run), its Playwright command
narrowed by `-g` to this test, `--retries=0`, one worker, from the scratch tree's `e2e` folder. The author's tree was
not edited; the servers were stopped after each run.

## Break

The assistant's answer text is not drawn in the conversation.

```diff
diff --git a/voc-datalake/frontend/src/assistant/components/MessageList.tsx b/voc-datalake/frontend/src/assistant/components/MessageList.tsx
--- a/voc-datalake/frontend/src/assistant/components/MessageList.tsx
+++ b/voc-datalake/frontend/src/assistant/components/MessageList.tsx
@@ -208,7 +208,7 @@
 function AnswerBody({ message, thread, page }: Readonly<{ message: AssistantMessage; thread: ThreadState; page: PageContext }>) {
   const focusGroup = ownEntry(thread.focusGroups, message.id)
   // A synthesis' markdown is what the model reads in a later turn; the person reads its card.
-  const text = focusGroup?.synthesis === undefined ? message.content ?? '' : ''
+  const text = ''
   return (
     <>
       {text !== '' && (
```

## Red

```
[1/1] [admin] › tests/assistant-workspace-plan.spec.ts:54:3 › the owner's request in a workspace that shares the deployment's data › in Acme Outfitters the notice is always shown, and no card holds a refused write
  1) [admin] › tests/assistant-workspace-plan.spec.ts:54:3 › the owner's request in a workspace that shares the deployment's data › in Acme Outfitters the notice is always shown, and no card holds a refused write
    Error: expect(locator).toContainText(expected) failed
    Locator: getByRole('log', { name: 'Conversation' }).visible().first()
    Expected substring: "Projects, people and agents are shared across the deployment until workspaces are switched on: do this outside a workspace or in the default workspace."
    Received string:    "Import the Example Air app reviews and make a project with personas, a PR/FAQ and a prototype.CopyPropose planwaiting for your approval"
    Timeout: 15000ms
      - Expect "toContainText" getByRole('log', { name: 'Conversation' }).visible().first() with timeout 15000ms
      - waiting for getByRole('log', { name: 'Conversation' }).visible().first()
           - unexpected value "Import the Example Air app reviews and make a project with personas, a PR/FAQ and a prototype.CopyPropose planwaiting for your approval"
      60 |     await openFloating(page)
      61 |     await ask(page, REQUEST)
    > 62 |     await expect(conversationLog(page)).toContainText(SHARED)
      63 |     // A reduced plan's card follows, never with a write the workspace refuses.
```

The spec's own `toContainText` on the conversation log failed: the server's sentence was not shown.

## Green

Three runs on the staged tree (the break restored from a byte copy, compared equal), each on a fresh mock and Vite,
with no retry:

```
[1/1] [admin] › tests/assistant-workspace-plan.spec.ts:54:3 › the owner's request in a workspace that shares the deployment's data › in Acme Outfitters the notice is always shown, and no card holds a refused write
  1 passed (6.3s)
```

```
[1/1] [admin] › tests/assistant-workspace-plan.spec.ts:54:3 › the owner's request in a workspace that shares the deployment's data › in Acme Outfitters the notice is always shown, and no card holds a refused write
  1 passed (5.5s)
```

```
[1/1] [admin] › tests/assistant-workspace-plan.spec.ts:54:3 › the owner's request in a workspace that shares the deployment's data › in Acme Outfitters the notice is always shown, and no card holds a refused write
  1 passed (5.8s)
```

## Reasons

- **tests_item**: in a workspace that shares the deployment's data the same request shows the server's sentence as the stream's own notice, and the reduced plan's card holds no refused write (no project create). This is the page's half only: the answer is the dev mock's scripted assistant
  (mock-assistant-plans.js, from the mock's own copy of the server's rule), so none of the stream's refusal is on this
  path. That half is pinned at unit level (run.workspace-sharing.test.ts drives runAssistant end to end) and closed by
  the item's `e2e live-only` exemption's live check.
- **real_path**: the real app (Vite over the scratch frontend: the floating assistant, its conversation log and the
  plan card) against the dev mock's chat stream; the workspace entered through its picker.
- **fails_on_break**: with the answer's text not drawn, the spec fails at its own check of the server's sentence.
- **not_tautology**: the request, the server's sentence and the card are the spec's literals and the mock's script.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`.
- **runs_in_gate**: a spec in the mock run's list, named by `-g`, run alone on its own fresh mock.
