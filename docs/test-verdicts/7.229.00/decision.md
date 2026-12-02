---
item: 7.229.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/137
sha: ec52a0d28
tree: a50d2e580f3adedff730b3b62f8fd29f3159a37a
---

## Reasons

7.229.00 repairs the loss of ranged citations the Mac's b- check of 7.223.00 found (run 01M8V6RFSDHM52JPCK331BA2ZT): the tests mapper's divide by zero (tests/test_ops.py:18-20 only) and coverage gaps (:1-20 only) were dropped for their citation, and tested operations kept only :3 of five. The cause: the run's end kept a citation only as path:line. The regression test is runtime/test/test_engineering_ranged_citations.py::test_the_b_checks_ranged_citations_are_kept_whole, the run's three notes through the run's end, red at its own assertion with the reader taking one line only (the code before). The other tests pin the one reading of a line or span (ASCII digits, at most nine, first no later than last), the run's end's window on both ends and from line 1, the refresh's check by the span's last line, and the harness's check: a span taken, refused past the end by its last line or from line 0, near a name when any of its lines is (also when it runs on past the window, and on a definition line), and shown as cited in its refusal.

Agreed. The code is ec51f6ac7's, apart from 7.226.00's base lines in notes.py. It repairs a loss a live run met, so the kind is fix. I judged all 13 tests on breaks of my own, one rule each over these 13 and 7.225.00's 18, and recorded each on a break red at its own assertion, then green 3/3. The regression test is recorded on the run's end keeping a span cut to its first line. My first break, spans refused outright, dropped the note and failed the test's `cited[claim]` lookup with a KeyError. voc-lead's checks hold:
- one reading of a line or span at all three checks: notes.py, understand.py and role_tools.py each call `outputs.cited_span`, and none parses a citation itself (no `rpartition(':')` left in them). The run's end reading its own way turns 4 of the tests red;
- a backwards span and line 0 are still refused. Line 0 is red on the harness's and on the run's end's own break. A backwards span read as given turns no registered test red, but three cases that run in validate are red: `[backwards]` of the read-one-way and the run's-end tests, and 7.225.00's `[a-backwards-span]`;
- the regression test is red on the code before.
