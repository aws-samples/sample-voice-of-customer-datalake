---
item: 7.225.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/133
sha: 9d53c124f
tree: 28ff6acfbbf40889aa6a7a23c414c81237b170c3
---

## Reasons

7.224.00 repairs wrong line citations the Mac's live check of 7.218.00 found (run 01M8TR1E: calculator v7 cited divide's zero check at ops.py 13-16 and percent_of at 19-21; the file has them at 18-19 and 23-25). The cause: the harness's read_file gave the mapper raw text, so it counted lines itself, and no citation was checked. The regression test is runtime/test/test_engineering_citations.py::test_the_b_checks_shifted_citations_are_refused_naming_where_the_code_is: v7's own notes on a copy of ops.py; the percent_of note, cited 2 to 4 lines above its def, is refused naming lines 23-24, red at its own assertion with the check off (the code before). The zero note passes, because one of its citations is divide's own def line, which covers the body below it; the numbered read is what fixes that count. The other tests pin the numbered read (the mapper's, another role's unchanged unless it asks), the window (one line before to fifteen after, sixteen refused, two before refused), a definition line covering its body in each language, a name after a dot left unchecked, a CamelCase name checked only in backticks, the checkout and shape checks (no file, no folder, past the end, line 0, a range, a bare path, outside), the refusal's hint, shas and URLs left unchecked, and git's line numbering.

Agreed. The code is 5f973e802's in the eight files the carry changes. The first line's "7.224.00" is the author's number, before the carry renumbered it 7.225.00. It repairs wrong citations a live run made, so the kind is fix. I judged all 18 tests on breaks of my own, one rule each over all 18, and recorded each on a break red at its own assertion, then green 3/3. The regression test is red with the check off, the state before the fix. voc-lead's checks hold:
- another role's read_file is unchanged, so a fixer can't write numbers into a file: red with every role's read numbered;
- the refusal names the identifier's real lines: red when it names the cited lines instead;
- no repository text reaches a log: the new path has no log call, and the refusal goes back to the model only, as the tool's error.
