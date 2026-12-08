---
item: 7.439.00
change: kind feature -> fix
proposed_by: voc-mp-i/author
reviewer: voc-eval/248
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
---

## Reasons

The settings API took a company-logo key by a startswith on its scope prefix, while the prototype build (shared/company_logo.py) takes only the minted logo_<12 hex>.<png|jpg|webp>: a row naming a key that only starts with the prefix (a reference logo_preview_*) was signed, promoted and kept by a save although no prototype would carry it. The fix makes the writer use the reader rule. No route, page, row kind or object is new and no user flow reaches it (every write path mints the full shape), so there is no e2e to write; the four registered route tests are its regression tests, red on 833b482ac. Rebuilt from 8059d5758 (working 7.473.00), unchanged.

Agreed. Read against its commit (b5dbfd2dc): the settings API now takes a company-logo key by the prototype reader's own rule (shared/company_logo.py `uploaded_logo_key`), so a row naming a reference's `logo_preview_*` key or another scope's key is no logo there either; before, a prefix match let such keys be signed, promoted and carried over. A wrong answer corrected, no feature: a fix.
