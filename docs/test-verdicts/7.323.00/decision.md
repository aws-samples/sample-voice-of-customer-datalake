---
item: 7.323.00
change: kind feature -> plumbing
proposed_by: voc-mp-i/author
reviewer: voc-eval2/1
sha: c92ac348a
tree: f9877e613d9b0839a347874122bdcdf655a64535
---

## Reasons

Behind the projects' switch (off by default; RESOLVE): with it off nothing changes. With it on, two failure paths of part 2b's routes change: a workspace's archive writes its audit row before its delete (a record refused is a 500 with the copies kept), and the settings worker records unreadable workspace tokens as an error to retry instead of reading them as none. No new route, row kind, grant or page; the unit cases pin both (two registered pytest, and 7.320.00's 503 case now pinning the attempt recorded first). As 7.320.00, plumbing.

Review (voc-eval2/1), agreed: kind plumbing. Read at d1ae85112 (tree 6945c2d3), stacked on 7.341.00, in a scratch tree
equal to it. With the switch off, both paths are the deployment's, as before:
- **The archive.** `_delete_reference_copies(table, ref_id, None)` deletes, then records through `record_delete`,
  exactly as before. The record-first branch runs only for a workspace.
- **The worker.** `_design_tokens(None, strict=True)` is `_read_integration_secret()`, as before. `DepsUnavailable` is
  raised only by a workspace's strict read, so the deployment's refresh never takes the new branch.
- **Its tests.** Both are accepted, each red on a break of its own, then green 3x:
  - a refused record no longer stopping the delete (200 for 500);
  - the unreadable tokens' error not recorded (the row holds no `error`). A lenient read is red too, but as a
    TypeError from the test's own recorder, so the error's record is the registered break.
- **7.335.00's 503 test** now pins the attempt recorded first. Its record (my 06:01 verdict) is restated at the carry:
  its break, S3's refusal swallowed, still makes it red (200 for 503).
- This answers my 06:01 note (slice 1's audit row after the delete). No new route, grant or page.
- **On the train** as 7.323.00 (first judged as 7.344.00 at d1ae85112): every record replayed at c92ac348a (tree f9877e61), in a scratch tree equal to it, each test red on its break again, then green 3x, and accepted.
  A new test on the train, `test_a_workspace_with_no_saved_tokens_refreshes_with_none_never_an_error`, is accepted: red when none saved is taken for unreadable (a `DepsUnavailable` raised inside its assertion).
