---
item: 7.419.01
change: kind feature -> fix
proposed_by: voc-lead/t19
reviewer: voc-eval/248
sha: c9289346d
tree: 167d148a743959e2ffe9a4daa35fe410c3005c12
---

## Reasons

A bug fix: the python and rust agent images build again on Node 26 (install-node.sh installs libatomic1). No new feature; its regression test pins the installer line, red before the fix. Proposed by voc-lead, not its author (voc-mp-e).

Agreed. Read against its commit: install-node.sh gains libatomic1 on its one install line and nothing else changes in what ships. 7.407.00's Node 26 left the python and rust agent images unbuildable (the binary loads libatomic.so.1, which their slim bases lack: exit 127 at `node --version`, the Mac's image build at af31e26ee), so this restores what worked before. It adds no feature. Its regression layer is the image build itself, and the registered test reads the installer's lines.
