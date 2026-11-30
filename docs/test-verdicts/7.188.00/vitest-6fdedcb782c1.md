---
item: 7.188.00
test: voc-datalake/frontend/src/components/SourcesManager/erasureParts.test.tsx::ErasureJobDetails > lists a linked_files_more item's upload folders apart, never as S3 import originals
digest: 02e09c36d638bc10eeaf237bb17b4017000c315776796e0e9bbbd23bd863ea0d
verdict: ACCEPT
evaluator: voc-eval/89
author: voc-mp-c/author
sha: 265072766
tree: 12fc2d247e01c808bebd9628176defdd42436703
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The erasure review list lists only the whole-file folders' keys as uploads kept because they also hold rows that were not erased; every other kept file is a stored copy, listed apart with its own label (kept because the erasure could not tell whether it holds only this person's rows; nothing deleted), and a linked_files_more item's upload folders are listed apart from the S3 import originals' folders.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasureParts.test.tsx -t '^ErasureJobDetails > lists a linked_files_more item'"'"'s upload folders apart, never as S3 import originals$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the author's final staged tree (voc-mp-o on 265072766, tree above; nothing unstaged). The author's tree was not edited. Recorded at 265072766, the staged tree's base on origin.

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
     × lists a linked_files_more item's upload folders apart, never as S3 import originals 173ms
 Test Files  1 failed (1)
      Tests  1 failed | 24 skipped (25)
 FAIL  src/components/SourcesManager/erasureParts.test.tsx > ErasureJobDetails > lists a linked_files_more item's upload folders apart, never as S3 import originals
AssertionError: expected [ 'ws/ws_1/raw/s3_import/' ] to strictly equal [ 'raw/csv_upload/' ]
- Expected
+ Received
-   "raw/csv_upload/",
+   "ws/ws_1/raw/s3_import/",
 ❯ src/components/SourcesManager/erasureParts.test.tsx:60:92
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/components/SourcesManager/erasureParts.test.tsx > ErasureJobDetails > lists a linked_files_more item's upload folders apart, never as S3 import originals 159ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
```

```
✓ src/components/SourcesManager/erasureParts.test.tsx > ErasureJobDetails > lists a linked_files_more item's upload folders apart, never as S3 import originals 203ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
```

```
✓ src/components/SourcesManager/erasureParts.test.tsx > ErasureJobDetails > lists a linked_files_more item's upload folders apart, never as S3 import originals 226ms
 Test Files  1 passed (1)
      Tests  1 passed | 24 skipped (25)
```

## Reasons

- **Tests the item.** A linked_files_more item's upload folders are listed apart, under their own label, never as S3 import originals.
- **Real path.** The real `ErasureJobDetails` and its `reviewGroups` over a literal job; nothing mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the folder kinds swapped, the upload folders list holds the S3 import folder.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/89 on voc-mp-c's tree 12fc2d247 (the copies label changed after the validate: a copy holding others' rows must have every version deleted and be uploaded again without this person's rows): the same break; the Command, Break, Red and Green above are this run's.
