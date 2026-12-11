---
item: 7.515.00
change: retire voc-datalake/frontend/e2e/tests/boards-public-workspace.spec.ts::a workspace's public board (/board/<workspace>/<board>) > a board-session visitor reads the workspace board, filing closed; an unknown workspace is not found
proposed_by: voc-mp-g
reviewer: voc-eval/248
sha: 7bbe541a2a70d25292f1d425c61d7c692f5636e2
tree: 4f6aa2cb36c470314b848f34248af0b4ae202b96
---

## Reasons

F3 (a) lifted the refusal it pinned. Now covered by the same spec's 'a board-session visitor reads the workspace board, with New request and +1; an unknown workspace is not found' (registered for 7.557.00: the board, its request, X-Board-Workspace on every call, New request and +1 offered, an unknown workspace not found)
