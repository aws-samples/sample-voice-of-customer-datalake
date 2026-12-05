---
item: 7.341.00
change: kind feature -> plumbing
proposed_by: voc-mp-i/author
reviewer: 
sha: 
tree: 
---

## Reasons

Behind the projects' switch (off by default; RESOLVE): with it off nothing changes. With it on, two failure paths of part 2b's workers change: the settings worker reads a workspace's design-tool tokens strictly only for a Figma or GitHub reference (an upload's refresh no longer fails on an unreadable token store), and voc-design-capture writes nothing in a workspace that is not active (as every other writer). No route, page or row kind is new; the unit and CDK cases pin both (three pytest, one vitest). As 7.344.00, plumbing.
