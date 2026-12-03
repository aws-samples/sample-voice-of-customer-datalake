---
item: 7.249.00
change: exemption all no-behaviour f850dc36742e
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/160
sha: c234f26e2
tree: 758371c25d33b5b7152ff3b1196d6dbe0c822217
---

## Reasons

Agreed. The reason's digest is f850dc36742e, and it describes the release as staged: `git diff --cached --stat HEAD` on
401c4335 (the tree the tests were recorded on; 758371c2 adds only the registry and records) lists three new test
modules, CHANGELOG, the version files, the CDK baseline and the registry, and no production code. So no behaviour a
person or a caller sees changes, in any layer. What it adds is coverage of 7.237.00's rules: its 8 tests are accepted
under 7.237.00, each red at its own assertion on a break that hands its call no workspace.
