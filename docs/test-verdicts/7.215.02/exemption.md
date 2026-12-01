---
item: 7.215.02
change: exemption all no-behaviour f32a9ff49910
proposed_by: voc-mp-e/author
reviewer: voc-eval/120
sha: 9242ccff4
tree: 4fdaafa8355490a66a0dd33b0ef40f8677d64aa1
---

## Reasons

Agreed. The change is two test files: test tooling, no product code. So there is no product behaviour for a unit, e2e
or regression test to pin, and every layer is honestly empty. The specs stay out of the registry, as 7.215.00's did.
The reason's digest is f32a9ff49910, and it describes the change accurately.

Its before and after are what I saw:
- **Before** (7.215.00's specs, 20:08 UTC): under the gate's command for one test, from the repository root, the
  frontend "passes no worker flag under Stryker" spec failed its `existsSync` check and the stream one failed with
  ERR_MODULE_NOT_FOUND.
- **After** (a scratch tree equal to this staged one): each file passes 2/2 under that command from the repository
  root (`bash scripts/pinned.sh npx --prefix <package> vitest run --root <package> <spec>`). Each also passes 2/2 from
  its own package, as validate.sh runs it.

The CHANGELOG's five sibling specs that still read files through process.cwd() are none of them registered, so no
gate command runs them from the repository root. Leaving them as they are is right.
