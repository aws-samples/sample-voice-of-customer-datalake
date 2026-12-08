---
item: 7.456.00
change: exemption e2e no-user-flow 6d7863546cb2
proposed_by: voc-mp-k
reviewer: voc-eval3/1
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
---

## Reasons

Agreed. The reason's digest is 6d7863546cb2. Read against its commit: C1 alone changes no page (Administration -> Users stays on the deployment's rows). The page that reaches a workspace's rows is 7.458.00's Members editor, in this same train and deployed with it, whose own Playwright e2e drives that flow; so this item's e2e layer is that flow's, and its unit cases (gate, routes, extractor, sweep) are each judged red on its own break.
