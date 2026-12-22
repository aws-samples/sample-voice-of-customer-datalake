---
item: 7.627.00
test: voc-datalake/frontend/e2e/tests/persona-avatar-not-made.spec.ts::a persona whose avatar could not be made > an editor is offered Regenerate, which asks first, and the note goes once the avatar is made
digest: f37c1a438b09cc8d851e467ff392c64ad1cd62daa222cec7c1ef5bb04853c55e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/persona-avatar-not-made.spec.ts -g '(^| )a persona whose avatar could not be made an editor is offered Regenerate, which asks first, and the note goes once the avatar is made$'
```

Every run below is this command, on the dev mock of a scratch tree whose files were made equal to the `sha` above, through the repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree was not edited.

## Break

The note's Regenerate is never offered, an editor's included.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/PersonaDetailView.tsx b/voc-datalake/frontend/src/pages/ProjectDetail/PersonaDetailView.tsx
--- a/voc-datalake/frontend/src/pages/ProjectDetail/PersonaDetailView.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/PersonaDetailView.tsx
@@ -154,7 +154,7 @@
         </div>
         <AvatarRegenerationStatus isPending={avatar.isPending} failed={avatar.failed}
           notMade={persona.avatar_failed === true && !shown.avatar_url}
-          retry={canEdit ? <RegenerateAvatarButton avatar={avatar} label={t('personas.avatarNotMadeRetry')} /> : null} />
+          retry={null} />
         {canPromote ? <PromoteStatus promote={promote} /> : null}
         <GeneratedPersonaFeedback persona={persona} scope={scope} />
       </div>
```

## Red

```
[1/1] [admin] › tests/persona-avatar-not-made.spec.ts:80:3 › a persona whose avatar could not be made › an editor is offered Regenerate, which asks first, and the note goes once the avatar is made
  1) [admin] › tests/persona-avatar-not-made.spec.ts:80:3 › a persona whose avatar could not be made › an editor is offered Regenerate, which asks first, and the note goes once the avatar is made
    Error: persona-avatar-not-made-regenerate: <out>/red/screens/admin-dark-persona-avatar-not-made-regenerate.png
    expect(received).toStrictEqual(expected) // deep equality
    - Expected  - 1
    + Received  + 3
    - Array []
    + Array [
    +   "TimeoutError: locator.click: Timeout 20000ms exceeded.",
    + ]
       99 |       },
      100 |     })
    > 101 |     expect(problems, `persona-avatar-not-made-regenerate: ${record.screenshot ?? ''}`).toStrictEqual([])
      102 |   })
      103 | })
      104 |
  1 failed
    [admin] › tests/persona-avatar-not-made.spec.ts:80:3 › a persona whose avatar could not be made › an editor is offered Regenerate, which asks first, and the note goes once the avatar is made
```

## Green

After `PersonaDetailView.tsx` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/persona-avatar-not-made.spec.ts:80:3 › a persona whose avatar could not be made › an editor is offered Regenerate, which asks first, and the note goes once the avatar is made
  1 passed (4.6s)
```

```
[1/1] [admin] › tests/persona-avatar-not-made.spec.ts:80:3 › a persona whose avatar could not be made › an editor is offered Regenerate, which asks first, and the note goes once the avatar is made
  1 passed (4.5s)
```

```
[1/1] [admin] › tests/persona-avatar-not-made.spec.ts:80:3 › a persona whose avatar could not be made › an editor is offered Regenerate, which asks first, and the note goes once the avatar is made
  1 passed (4.6s)
```

## Reasons

- **Tests the item.** An editor is offered Regenerate, which asks first, and the note goes once the avatar is made.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the note's Regenerate is never offered, an editor's included), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-d's avatars part B, the note, and its mock spec; voc-lead 12-21 21:34) at 30e8fe5f7 with 7.627.00's working tree.
