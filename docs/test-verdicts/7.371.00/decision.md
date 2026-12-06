---
item: 7.371.00
change: kind feature -> plumbing
proposed_by: voc-mp-g/author
reviewer: voc-eval3/1
sha: 6aea60dc27e9221ffe66262a893c7d8ee548f02f
tree: b426de21797f88623dae38c464adb8a26f144653
---

## Reasons

No behaviour anyone sees changes: with the projects seam's RESOLVE off no draft runs in a workspace, and every deployment draft and build reads the deployment's design system and logo as before (the deployment's logo key rule is the same: every write path mints company-context/design/logo_<12 hex>.<png|jpg|webp>, which workspace=None still accepts and nothing else, pinned by test_company_logo.py's TestLogoKeys, unchanged in what it asserts); the IAM resources it adds name only workspace logo keys no job reads before the flip.
