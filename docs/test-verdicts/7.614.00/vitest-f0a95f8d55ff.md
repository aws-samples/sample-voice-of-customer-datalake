---
item: 7.614.00
test: voc-datalake/frontend/src/pages/WorkspaceSettings/WorkspaceDeleteCard.test.tsx::WorkspaceDeleteCard > sends the slug and the reason, then says when nobody can open it and that its data goes later
digest: 4e35aa3ce49565997472fc5c31b2ed02b781325674b83d98f538f24fda5d1386
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 227b080bb
tree: fac0c80e267ff9cb2eb1fe5819f42eac0a97954d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/WorkspaceSettings/WorkspaceDeleteCard.test.tsx -t '^WorkspaceDeleteCard > sends the slug and the reason, then says when nobody can open it and that its data goes later$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The dialog passes no window to its sentence.

```diff
diff --git a/voc-datalake/frontend/src/pages/WorkspaceSettings/WorkspaceDeleteCard.tsx b/voc-datalake/frontend/src/pages/WorkspaceSettings/WorkspaceDeleteCard.tsx
--- a/voc-datalake/frontend/src/pages/WorkspaceSettings/WorkspaceDeleteCard.tsx
+++ b/voc-datalake/frontend/src/pages/WorkspaceSettings/WorkspaceDeleteCard.tsx
@@ -96,7 +96,7 @@
         <h2 id={titleId} className="dialog-title">{t('workspaces.delete.doneTitle', { name })}</h2>
       </div>
       <div className="dialog-body space-y-2" role="status">
-        <p className="text-sm text-text">{t('workspaces.delete.doneGone', { seconds: MEMBERSHIP_TTL_SECONDS })}</p>
+        <p className="text-sm text-text">{t('workspaces.delete.doneGone', { seconds: MEMBERSHIP_TTL_SECONDS * 0 + 0 })}</p>
         <p className="text-sm text-muted">
           {time === '' ? t('workspaces.delete.doneBackground') : t('workspaces.delete.doneBackgroundAt', { time })}
         </p>
```

## Red

```
     × sends the slug and the reason, then says when nobody can open it and that its data goes later 291ms
 Test Files  1 failed (1)
      Tests  1 failed | 13 skipped (14)
 FAIL  src/pages/WorkspaceSettings/WorkspaceDeleteCard.test.tsx > WorkspaceDeleteCard > sends the slug and the reason, then says when nobody can open it and that its data goes later
Error: expect(element).toHaveTextContent()
 ❯ src/pages/WorkspaceSettings/WorkspaceDeleteCard.test.tsx:134:18
```

## Green

After `WorkspaceDeleteCard.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/WorkspaceSettings/WorkspaceDeleteCard.test.tsx > WorkspaceDeleteCard > sends the slug and the reason, then says when nobody can open it and that its data goes later 278ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
 ✓ src/pages/WorkspaceSettings/WorkspaceDeleteCard.test.tsx > WorkspaceDeleteCard > sends the slug and the reason, then says when nobody can open it and that its data goes later 301ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

```
 ✓ src/pages/WorkspaceSettings/WorkspaceDeleteCard.test.tsx > WorkspaceDeleteCard > sends the slug and the reason, then says when nobody can open it and that its data goes later 304ms
 Test Files  1 passed (1)
      Tests  1 passed | 13 skipped (14)
```

## Reasons

- **Tests the item.** Sends the slug and the reason, then says when nobody can open it and that its data goes later.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the dialog passes no window to its sentence), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 on voc-lead's 7.614.00 first commit (227b080bb, voc-mp-d's ten among it). The break is the one this test was pre-judged on (GO).
