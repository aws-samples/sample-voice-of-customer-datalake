---
item: 7.445.01
change: exemption all no-behaviour 6aab6eee50b7
proposed_by: voc-mp-k
reviewer: voc-eval/248
sha: a38210c7d
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
---

## Reasons

Agreed. The reason's digest is 6aab6eee50b7. No person or deployment sees a change, so no unit, e2e or regression test of the product could observe it. Read against its commit (ece5e29ea): scripts/lib/load-wait.sh (macOS's load read by sysctl, numbers read under LC_ALL=C, the default limit from the machine's online CPUs), its tests (scripts/load-wait.test.mjs), validate.sh's and CONTRIBUTING's lines, the registry's own format and the version records; no file the product ships, no stack and no CI step changes, so no behaviour a person or a deployment sees can.
