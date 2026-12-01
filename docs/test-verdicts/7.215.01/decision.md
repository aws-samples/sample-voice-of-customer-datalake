---
item: 7.215.01
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/semver
reviewer: voc-eval/119
sha: 175eecac3
tree: a2ed57861eb9c63b69e6b224ae7eed90fb6b3b62
---

## Reasons

Tooling only: scripts/check-version.mjs (a validate.sh step) refuses a package.json version with a leading zero, and its test file gains one test. No product root changes (no app code, route, stored data or stack), so no behaviour of the product changes.

Agreed. The staged change is scripts/check-version.mjs (one pattern and one refusal in `semverParts`) and its test file. The rest is the CHANGELOG, the six version files at 7.215.1, the baseline's four template hashes (which move with the version), the registry and this record. Nothing under a product root changes. `semverParts` reads only the package.json versions; the CHANGELOG's padded headings go through their own pattern (`RELEASE`), so they are unaffected.
