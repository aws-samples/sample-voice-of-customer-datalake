---
item: 7.228.00
change: exemption all no-behaviour b4e20332f292
proposed_by: voc-lead-3h/devwin
reviewer: voc-eval/136
sha: 010e34949
tree: c5417871847f09e6a31a7e262589d32630298583
---

## Reasons

Agreed. The change is the project's dev tooling, a README note and two patch-level dependency fixes from npm's own
resolution: no product code, so no product behaviour for a unit, e2e or regression test to pin, and every layer is
honestly empty. The reason's digest is b4e20332f292, and it describes the change accurately.

The tooling fix is pinned by scripts/dev-npm.test.mjs, which runs in validate.sh's node step. I ran it in a scratch tree
equal to the staged one (its scripts/ unchanged since 49a30fcf). It is green, and each break below goes red at its own
assertion, then green 3/3 after a byte-identical restore:
- the old choice back (`npm.cmd` on Windows and `npm` elsewhere, with no shell, `npm_execpath` unread);
- a Windows argument with a space passed unquoted;
- an argument cmd.exe reads as an operator passed through, not refused (`a&b`);
- any `npm_execpath` taken as npm's CLI (another package manager's).
