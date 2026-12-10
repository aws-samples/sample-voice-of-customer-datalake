---
item: 7.552.00
change: exemption e2e no-user-flow 2f8961c99721
proposed_by: voc-mp-h
reviewer: voc-eval/248
sha: 0016572fe
tree: 10a609b63fa153e73ed4d3721965ff7a1d40c5fb
---

## Reasons

Agreed. The reason's digest is 2f8961c99721. What changes is the core stack's enableProjectsTtl flag, off by default, which turns on voc-projects' TTL, and a read-only operator scan; M3-4's route and M4's rollback take a swept link for an expiry. Every reader already answers a missing review link as an expired one, so the rows the TTL removes are ones they take for gone, and no page, route answer or flow a person sees changes. Its accepted CDK tests pin the TTL off by default and on with the flag; its pytest run the scan and the route on moto.
