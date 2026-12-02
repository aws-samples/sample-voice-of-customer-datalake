---
item: 7.226.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/134
sha: 3cf53836f
tree: a36ab34ec3aa049256524524330353173eae0cd2
---

## Reasons

7.226.00 repairs two losses of notes the Mac's b- check of 7.223.00 found (run 01M8V6RFSDHM52JPCK331BA2ZT): the tests mapper's notes citing only root files (pyproject.toml, requirements-dev.txt) were dropped by the package-prefix rule, and claims kept with some of their citations refused reached the draft with nothing to say so (tests v6's tested operations and import of code under test, citing only tests/test_ops.py:3). The regression tests are runtime/test/test_engineering_understand_root_files.py::test_the_b_checks_root_file_notes_reach_the_tests_draft and runtime/test/test_engineering_thinned_claims.py::test_the_b_checks_thinned_claim_is_marked_for_the_approver, both on the run's notes and red at their own assertions on the code before. The other tests pin a root file kept beside a package's own code, never deciding where a note goes, kept with its mapper's package when the root is mapped, a file in an unmapped folder still dropped; the mark counted once per refused citation and never for the cap, the approver's only, stored only when there is one and read back only in its bounds, kept through a merge in either order, carried by a claim the refresh finds again, never put on a person's edit, and cleared on a claim kept from an approved version.

Agreed. The code is 57333b13e's, apart from 7.225.00's base lines. It repairs two losses a live run met, so the kind is fix. I judged all 17 tests on breaks of my own, one rule each over all 17, and recorded each on a break red at its own assertion, then green 3/3. Two first picks failed the root-file tests' `cited[claim]` lookup with a KeyError (the note gone), so those two are recorded on breaks that leave the note in place with the wrong citations. Of voc-lead's checks:
- the reduce's matching ignores `refused`: it matches notes by `key`, derived from the claim, never by equality. But equality itself is pinned by no test: with `compare=False` removed, all 17 stay green;
- neither the agents' read nor the published docs carry the mark: red with the mark shown outside the approver's render;
- a root file alone never routes a note: red with a moved note losing its root-file citations, and with the root file deciding where it goes.
