---
item: 7.188.00
test: voc-datalake/frontend/src/components/SourcesManager/erasureParts.test.tsx::ErasureJobDetails > lists a linked_files_more item's upload folders apart, never as S3 import originals
digest: 5508aa2a7e210df02d142c6a713d81a420c333d432b660b8b4e738cc29e5f6bf
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-c/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A fix to the erasure panel's review list (TENETS.md D5): a stored copy the erasure kept no longer reads as an upload "that also holds rows that were not erased", which is untrue of a copy that may ho…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasureParts.test.tsx -t '^ErasureJobDetails > lists a linked_files_more item'"'"'s upload folders apart, never as S3 import originals$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from the root of a scratch tree whose `voc-datalake` was made equal to the train's landing-fixes commit (the `tree` above); re-recorded at 3a35cad73: its test file changed on the train. The author's tree was not edited.

## Break

`reviewGroups` swaps the two folder kinds: an upload folder is listed among the S3 import originals' folders, and any other folder as an upload folder.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/erasureOutcome.ts b/voc-datalake/frontend/src/components/SourcesManager/erasureOutcome.ts
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureOutcome.ts
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureOutcome.ts
@@ -88,8 +88,8 @@
     if (DOCUMENT_KEY.test(key)) groups.documents.push(key)
     else if (PRODUCT_KEY.test(key)) groups.product.push(key)
     else if (SETUP_KEY.test(key)) groups.setups.push(key)
-    else if (UPLOAD_FOLDER_KEY.test(key)) groups.uploadFolders.push(key)
-    else if (key.endsWith('/')) groups.folders.push(key)
+    else if (UPLOAD_FOLDER_KEY.test(key)) groups.folders.push(key)
+    else if (key.endsWith('/')) groups.uploadFolders.push(key)
     else if (WHOLE_FILE_KEY.test(key) && !VERSIONED_COPY_KEY.test(key)) groups.uploads.push(key)
     else groups.copies.push(key)
   }
```

## Red

```
     × lists a linked_files_more item's upload folders apart, never as S3 import originals 98ms
 Test Files  1 failed (1)
      Tests  1 failed | 28 skipped (29)
 FAIL  src/components/SourcesManager/erasureParts.test.tsx > ErasureJobDetails > lists a linked_files_more item's upload folders apart, never as S3 import originals
AssertionError: expected [ 'ws/ws_1/raw/s3_import/' ] to strictly equal [ 'raw/csv_upload/' ]
- Expected
+ Received
-   "raw/csv_upload/",
+   "ws/ws_1/raw/s3_import/",
 ❯ src/components/SourcesManager/erasureParts.test.tsx:78:92
```

The failure is the test's own expectation, shown above.

## Green

After `erasureOutcome.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/erasureParts.test.tsx > ErasureJobDetails > lists a linked_files_more item's upload folders apart, never as S3 import originals 95ms
 Test Files  1 passed (1)
      Tests  1 passed | 28 skipped (29)
```

```
 ✓ src/components/SourcesManager/erasureParts.test.tsx > ErasureJobDetails > lists a linked_files_more item's upload folders apart, never as S3 import originals 97ms
 Test Files  1 passed (1)
      Tests  1 passed | 28 skipped (29)
```

```
 ✓ src/components/SourcesManager/erasureParts.test.tsx > ErasureJobDetails > lists a linked_files_more item's upload folders apart, never as S3 import originals 97ms
 Test Files  1 passed (1)
      Tests  1 passed | 28 skipped (29)
```

## Reasons

- **Tests the item.** Lists a linked_files_more item's upload folders apart, never as S3 import originals.
- **Real path.** The real `ErasureJobDetails` and its `reviewGroups` over a literal job; nothing mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (`reviewGroups` swaps the two folder kinds: an upload folder is listed among the S3 import originals' folders, and any other folder as an upload folder), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
