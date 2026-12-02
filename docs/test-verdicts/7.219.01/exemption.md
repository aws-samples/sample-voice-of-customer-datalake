---
item: 7.219.01
change: exemption all no-behaviour 9c62dcdfe7ca
proposed_by: voc-mp-d/author
reviewer: voc-eval/126
sha: 8edf185d5
tree: 9ecab449e53355a93e22e9dfc997c2de32c35358
---

## Reasons

Agreed. The change is the lint's reach and settings, a header, a test title and notes: tooling, no product code. So
there is no product behaviour for a unit, e2e or regression test to pin, and every layer is honestly empty. The
reason's digest is 9c62dcdfe7ca, and it describes the change accurately.

I checked the ruff step in a scratch tree equal to the staged one. The widened step
(`ruff check lambda plugins scripts templates/orchestration/images`) passes. The reason's proof holds both ways: with
kb.py's T201 entry dropped, the new path list is red (exit 1) and the old one green, and ruff.toml was restored byte
for byte.

The images' py311 target is preventive today. With it dropped, the step still passes, since no file there now
triggers a rule that asks for 3.12 syntax. It keeps a later pyupgrade fix from writing syntax the images' python3
3.11 cannot run, as its comment says.
