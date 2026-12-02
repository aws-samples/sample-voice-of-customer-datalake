---
item: 7.221.00
change: kind feature -> fix
proposed_by: voc-mp-e/author
reviewer: voc-eval/128
sha: 4e42b3a02
tree: a777314fb499da6b288403918b8883425867861f
---

## Reasons

A bug fix (voc-lead's 02:55: 'It's a bug, so it goes first'): a refused PRD, PR/FAQ or remix start said nothing, and a retry of a PRD + PR/FAQ after one refusal started the other again. No new flow: the wizards' existing final step and their existing error line. A fix needs an accepted regression test: the seventeen registered here, each seen red. The four through useProjectMutations and the five UI message cases are red on f3f39985c's product files, with the new docStarts.ts module added so the tests import. The other eight each turn red when their own wiring is broken alone. The three page tests: the retry passing nothing, no reset on close, no jobs wake. The hook's resetStarts test: no remix reset. The hook's untick test: the title counting only the retry's types. The module's throw test: a throw before the request escaping it, its type dropped (red on the reviewed, uncommitted tree a5ae17f55e). The two hand-over tests: each refusal not handed to its wizard.
