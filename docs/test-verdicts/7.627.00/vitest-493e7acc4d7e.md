---
item: 7.627.00
test: voc-datalake/frontend/src/pages/ProjectDetail/PersonaDetailView.avatarNotMade.test.tsx::An avatar that could not be made > tells a viewer without offering the button
digest: 71a10ac6c227944186e422161af4ad58122e1c06cfe9f9e2369ae1544e378b5c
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/PersonaDetailView.avatarNotMade.test.tsx -t '^An avatar that could not be made > tells a viewer without offering the button$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The note's Regenerate is offered to everyone, a viewer included.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/PersonaDetailView.tsx b/voc-datalake/frontend/src/pages/ProjectDetail/PersonaDetailView.tsx
--- a/voc-datalake/frontend/src/pages/ProjectDetail/PersonaDetailView.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/PersonaDetailView.tsx
@@ -154,7 +154,7 @@
         </div>
         <AvatarRegenerationStatus isPending={avatar.isPending} failed={avatar.failed}
           notMade={persona.avatar_failed === true && !shown.avatar_url}
-          retry={canEdit ? <RegenerateAvatarButton avatar={avatar} label={t('personas.avatarNotMadeRetry')} /> : null} />
+          retry={<RegenerateAvatarButton avatar={avatar} label={t('personas.avatarNotMadeRetry')} />} />
         {canPromote ? <PromoteStatus promote={promote} /> : null}
         <GeneratedPersonaFeedback persona={persona} scope={scope} />
       </div>
```

## Red

```
     × tells a viewer without offering the button 100ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/pages/ProjectDetail/PersonaDetailView.avatarNotMade.test.tsx > An avatar that could not be made > tells a viewer without offering the button
AssertionError: expected <button type="button" …(1)></button> to be null
- Expected:
+ Received:
 ❯ src/pages/ProjectDetail/PersonaDetailView.avatarNotMade.test.tsx:43:66
```

## Green

After `PersonaDetailView.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/ProjectDetail/PersonaDetailView.avatarNotMade.test.tsx > An avatar that could not be made > tells a viewer without offering the button 92ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/pages/ProjectDetail/PersonaDetailView.avatarNotMade.test.tsx > An avatar that could not be made > tells a viewer without offering the button 91ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/pages/ProjectDetail/PersonaDetailView.avatarNotMade.test.tsx > An avatar that could not be made > tells a viewer without offering the button 95ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Tells a viewer without offering the button.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the note's Regenerate is offered to everyone, a viewer included), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-d's avatars part B, the note, and its mock spec; voc-lead 12-21 21:34) at 30e8fe5f7 with 7.627.00's working tree.
