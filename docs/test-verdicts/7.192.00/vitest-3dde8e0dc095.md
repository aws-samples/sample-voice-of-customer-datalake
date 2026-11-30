---
item: 7.192.00
test: voc-datalake/frontend/src/components/DocumentComments/CommentedDocument.test.tsx::a quoted thread > notices a change made the moment its bubble shows, before it watches the content
digest: cf217b4054900f2fecdc46817175cef532d069a871a91f6b5d1f1e35e50de8f3
verdict: ACCEPT
evaluator: voc-eval/44
author: voc-mp-e/author
sha: a7c576ec6
tree: 48c8e3e83d91a8344de15b2a4e037060f2be0dff
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The comment rail notices a change of the document's text that comes while it is starting to watch it, and three specs that sometimes failed in a full validate now pass every time: the comment layout measures once more as its watch starts, the voice connection clears its end's grace and release timers when the session closes or the host comes back, and the document surface's spec loads the canvas editor's code while vitest collects it.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/DocumentComments/CommentedDocument.test.tsx -t '^a quoted thread > notices a change made the moment its bubble shows, before it watches the content$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5
prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose
`voc-datalake/frontend/src` was made equal to the author's staged tree 1b0ce8dc (nothing unstaged), with the same
top-level frontend files (only the version in package.json and its lock differ). The three files then registered passed 40 there
before the breaks. The author's tree was not edited. Recorded at a7c576ec6, as the author asked.

## Break

The comment layout's watch no longer measures once more as it starts (the new `scheduler.schedule()` removed).

```diff
diff --git a/voc-datalake/frontend/src/components/DocumentComments/useCommentLayout.ts b/voc-datalake/frontend/src/components/DocumentComments/useCommentLayout.ts
--- a/voc-datalake/frontend/src/components/DocumentComments/useCommentLayout.ts
+++ b/voc-datalake/frontend/src/components/DocumentComments/useCommentLayout.ts
@@ -229,9 +229,6 @@
     if (root === null) return noCleanup
     const scheduler = frameScheduler(measure)
     const stop = observeChanges(root, marginRef.current, scheduler.schedule)
-    // The content can change between the measure that found the root and this watch (the editor building its DOM):
-    // measure once more, so that change is not missed.
-    scheduler.schedule()
     return () => {
       stop()
       scheduler.cancel()
```

## Red

```
     × a quoted thread > notices a change made the moment its bubble shows, before it watches the content 5068ms
      Tests  1 failed | 17 skipped (18)
 FAIL  src/components/DocumentComments/CommentedDocument.test.tsx > a quoted thread > notices a change made the moment its bubble shows, before it watches the content
TestingLibraryElementError: Unable to find an element with the text: Not found in this version.
 ❯ src/components/DocumentComments/CommentedDocument.test.tsx:112:25
```

The test's one assertion, `expect(await screen.findByText('Not found in this version'))`, fails after its wait: the change made while the watch started is missed, so the thread is never moved to 'Not found in this version'. The query is the check here (the notice's presence is what the line asserts).

## Green

After `useCommentLayout.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/DocumentComments/CommentedDocument.test.tsx > a quoted thread > notices a change made the moment its bubble shows, before it watches the content 121ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/components/DocumentComments/CommentedDocument.test.tsx > a quoted thread > notices a change made the moment its bubble shows, before it watches the content 122ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/components/DocumentComments/CommentedDocument.test.tsx > a quoted thread > notices a change made the moment its bubble shows, before it watches the content 93ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

## Reasons

- **Tests the item.** A thread's quoted text is changed at the moment its bubble shows, after the layout has measured and before the content is watched; the rail must still notice and move the thread to 'Not found in this version'.
- **Real path.** The real CommentedDocument and its comment layout in the suite's DOM; the change is made to the real content node.
- **Not a tautology.** The expected texts, names and counts are literals of the test, read from the DOM or the fake
  timers, not values the code under test computed.
- **Fails on the break.** With the extra measure removed, the notice never appears (line 112).
- **Stable.** Green 3/3 after the restore, and the three files 40 passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Where it was run.** The runs above were made on tree 1b0ce8dc; the recorded tree, 48c8e3e8, differs from it only in the CHANGELOG, the registry and two other specs (DocumentSurface.test.tsx, VoiceSessionModal.test.tsx), and this test's digest is the same on both.
