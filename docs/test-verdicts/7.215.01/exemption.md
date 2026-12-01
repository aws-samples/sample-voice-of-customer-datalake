---
item: 7.215.01
change: exemption all no-behaviour 5a6414389115
proposed_by: voc-lead-3h/semver
reviewer: voc-eval/119
sha: 175eecac3
tree: a2ed57861eb9c63b69e6b224ae7eed90fb6b3b62
---

## Reasons

Agreed. The change is the repository's version check, a validate.sh step: tooling, not product code. So there is no
product behaviour for a unit, e2e or regression test to pin, and every layer is honestly empty. The reason's digest is
5a6414389115, and it describes the change accurately.

I ran its test in a scratch tree equal to the staged one. scripts/check-version.test.mjs is green, all of it. With
the refusal turned off (`if (false && LEADING_ZERO.test(version))`), the new test went red at its own assertion
(line 50, "Missing expected exception: 7.213.01"). After a byte-identical restore it was green 3/3. The step itself
(`node scripts/check-version.mjs`) passes on this tree: "version 7.215.1 matches CHANGELOG.md".

The pattern `(^|\.)0\d` refuses a zero followed by a digit at the start of any part (7.213.01, 7.212.00, 7.09.0,
07.1.0). It accepts a lone zero part and zeros after another digit (0.10.0, 10.0.0, 1.0.10, 7.100.0), as SemVer
requires.
