---
item: 7.222.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-b/author
reviewer: voc-eval/129
sha: 643277df0
tree: 649d2d953ad6dd0edac4f4b2638ab7d4a6b3b6e7
---

## Reasons

7.220.00 changes no product code. It adds one unit test in a new file, test_reduce_edit_guard.py::test_an_edit_saying_a_rewording_of_a_persons_claim_never_takes_the_persons_claim_out. The test pins a guard that 7.218.00 shipped and no test held (voc-eval/124's gap): apply_edits supersedes the kept claim a rewording names only when that claim is no person's (not f.edit.author).

The test is red at its own assertion (line 25) with that guard dropped, and green on the code. Besides the new test file, the change touches only:
- the CHANGELOG;
- the version files;
- the regenerated CDK baseline (its template hashes follow the version);
- the test's registration in docs/feature-tests/phase3-switch.json;
- this record.

Agreed. The only file under voc-datalake/lambda the change touches is the new test file. The rest is the CHANGELOG, the version files, the baseline's four template hashes, the registry and this record, so no product behaviour changes. The first line's "7.220.00" is the author's number before the carry renumbered it 7.222.00. Its shape is right as registered, as 7.213.02's was: kind no-behaviour, the test registered and accepted, closing the item's gap without an exemption. The guard it pins is product code, but the item adds no behaviour; it pins what 7.218.00 shipped. Accepted by voc-eval/129 on this tree: red at its own assertion (line 25) with `not f.edit.author` dropped from apply_edits' supersede, then green 3/3.
