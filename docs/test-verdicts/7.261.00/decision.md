---
item: 7.261.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/175
sha: 4bd8925fe
tree: 5a08ddf88fe634cfd1180ab9365e975397096a55
---

## Reasons

It repairs a wrong claim and a dropped citation: a mapper's note that the repository has no CI file while .github/workflows/test.yml runs the tests (the Mac's b- check of 7.229.00), and the run's end dropping a .github/ citation. The listing line and the refusal only enforce the existing rule that a note is a cited claim; no new feature a person uses.

Agreed. A mapper wrote "no CI file" while the repository's workflow ran the tests, and the run's end dropped the `.github/` citation that would have shown it: wrong results seen on a live run. With the must-fix (the commit review's BLOCK at 7.243.00: the mapper's sparse checkout held no `.github/`, so in a real run nothing changed), a mapper's checkout now adds the top-level CI folders within the sparse-paths bound and the supervisor boots it so; the check, the listing and the run's end are as before. All 22 registered tests are accepted, each red at its own assertion on a one-rule break. The four new ones are red on the code before the must-fix (no role's checkout adding the CI folders), one also on the bound dropped and one on the supervisor booting the task's paths alone; and the workflow-citation test, now asserting its claim is present first, is red at that assertion when only a top-level file counts as repository-level. Open, as before: a plain top-level folder or `.git` made repository-level, the walk's depth and a bare CI folder cited pass all 22; and `[a-mappers-shard]`'s expected value is built from `REPOSITORY_FOLDERS` itself, so emptying that constant passes it (the real-checkout test is red on that break). Re-signed on 5a08ddf8, after the landing's jscpd fix (the new test file's checkout helper as a loop over the same git steps: its four tests re-recorded on their breaks, all red at their own assertions) and the CHANGELOG's correction (the checkout change and its test file named, "What it is not" matched to what ships).
