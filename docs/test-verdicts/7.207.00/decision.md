---
item: 7.207.00
change: kind feature -> fix
proposed_by: voc-mp-e/author
reviewer: voc-eval2/1
sha: 05361349b
tree: ae58a611eb4bfe0b2f13f3a410548f6462259ba0
---

## Reasons

A production fix ships with KB-2: the quality gate's credential redaction (quality_gate/text.py) took time that grew with the square of a long run of name characters, so a long diff or a hostile file could hold the gate for hours. Its regression test is test_redaction_bounds.py::test_every_name_part_and_key_body_in_the_redaction_is_bounded, a pattern-shape check with no clock, red on the old patterns; the bound tests beside it pin what the new bounds mask. The rest of the release (the codekb indexer and reader, tree-sitter in the images) changes no behaviour: nothing in a run calls the indexer yet. (voc-eval2, 23:21: kind fix fits; the earlier plumbing proposal is withdrawn.)

Review (voc-eval2/1), agreed: kind fix. First reviewed on voc-mp-e's tree 9ad45db5. Again here at 05361349b (tree
ae58a611), the carry of voc-mp-e's 9ebc3ca2c, whose engineering and template files are staged byte for byte.

- **The fix is real and in production.** `quality_gate.text.redact` runs on every engineering path: transcripts, the
  board, the bus, connectors, agent memory and the coach. Its old patterns are quadratic on a long run of name
  characters. On a hostile megabyte the old ones had not returned after 300 s, against 0.30 s now.
- **Its regression test is accepted** (pytest-23721dd479a1.md, last at voc-mp-e's tree 29f9adc7, an ancestor's
  content). It has no clock, and is red on the release's parent and on a break of its own at its assertion, green 3x.
- **The narrower masking is pinned and stated.** The bound tests beside it pin what is no longer masked: a key block
  over 10,000 characters, a keyword past a name's 64th character, a name over 160, a bare config name part over 64.
- **The rest changes no behaviour.** The codekb indexer and reader are not called by any run yet, and the images get
  tree-sitter. Their three registered tests were accepted.
- The timing test's reject-1 stays on record, and that test stays unregistered as a guard.
