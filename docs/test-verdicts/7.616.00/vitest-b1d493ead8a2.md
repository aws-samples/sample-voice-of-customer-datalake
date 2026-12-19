---
item: 7.616.00
test: voc-datalake/frontend/src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx::a session's model fallback > joins the run header's sessions as the locale joins a list
digest: 35ac32ca0b1460ebe349c42e5e8c6ee030f3d3442d05dbe0b86ae2104c250fdd
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx -t '^a session'"'"'s model fallback > joins the run header'"'"'s sessions as the locale joins a list$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

The header's sessions are joined as English joins a list.

```diff
diff --git a/voc-datalake/frontend/src/pages/Agents/RunWorkspace/RunHeader.tsx b/voc-datalake/frontend/src/pages/Agents/RunWorkspace/RunHeader.tsx
--- a/voc-datalake/frontend/src/pages/Agents/RunWorkspace/RunHeader.tsx
+++ b/voc-datalake/frontend/src/pages/Agents/RunWorkspace/RunHeader.tsx
@@ -97,7 +97,7 @@
   const { t, i18n } = useTranslation('agents')
   const fell = agents.filter((agent) => agent.model_fallback !== null).map((agent) => agent.agent)
   if (fell.length === 0) return null
-  const listed = new Intl.ListFormat(i18n.language, { type: 'conjunction' }).format(fell)
+  const listed = new Intl.ListFormat('en', { type: 'conjunction' }).format(fell) // voc-eval break
   return (
     <p role="note" className="text-[13px] text-text break-words">
       {t('runWorkspace.header.modelFallback', { count: fell.length, agents: listed })}
```

## Red

```
     × joins the run header's sessions as the locale joins a list 60ms
 Test Files  1 failed (1)
      Tests  1 failed | 7 skipped (8)
 FAIL  src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx > a session's model fallback > joins the run header's sessions as the locale joins a list
TestingLibraryElementError: Unable to find an element with the text: 2 Sitzungen gingen für einen Teil ihrer Arbeit mit einem anderen Modell weiter: coordinator-1 und fixer-3. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text mat
 ❯ src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx:102:21
```

## Green

After `RunHeader.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx > a session's model fallback > joins the run header's sessions as the locale joins a list 61ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx > a session's model fallback > joins the run header's sessions as the locale joins a list 56ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/pages/Agents/RunWorkspace/ModelFallbackNote.test.tsx > a session's model fallback > joins the run header's sessions as the locale joins a list 71ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **Tests the item.** Joins the run header's sessions as the locale joins a list.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the header's sessions are joined as English joins a list), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28) at e25cf6149 with 7.616.00 in the tree.
