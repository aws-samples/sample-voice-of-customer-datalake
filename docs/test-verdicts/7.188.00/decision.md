---
item: 7.188.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/95
sha: a6f0f548a
tree: 1932f7f5a2ecb945af5873f23d7faa2baa6904f3
---

## Reasons

A bug fix (no new route, field, write or resource): the erasure panel labelled kept keys by shape with labels untrue of them: every kept non-folder key read as an upload 'that also holds rows that were not erased' (since 7.178.00 the list holds copies that may hold only the erased row), and every kept folder as an S3 import's originals (since 7.179.00 it holds upload folders for a linked_files_more item). reviewGroups now lists whole-file folders' files as uploads, every other kept file as a stored copy (with what to do: every version, the others' rows, a record), and upload folders apart from S3 import ones, in nine languages. Its regression tests, erasureParts.test.tsx 'lists a stored copy apart from uploads' and 'lists a linked_files_more item's upload folders apart' and erasureOutcome.test.ts's grouping cases, fail on the code before it, as does the dev-mock e2e erasure-review-copies.spec.ts.

Reviewed again on the carry onto 7.186.00 (a6f0f548a): the carried web app, mock, locale, script and e2e changes are bbf19aaef's line for line (the same 253 changed lines), so the first review (at 265072766) holds. The e2e was re-run on its break here (red, then green 3/3), and the vitest records still match the tests.
