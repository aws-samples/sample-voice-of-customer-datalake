---
item: 7.305.00
change: kind feature -> plumbing
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 0d60b9682
tree: a37d6d195ad83e37ce2a2de6e2b0e2a10a672f05
---

## Reasons

No behaviour change: Radar's and the categories' readers take their workspace by name with no default and join the keyword guard; every caller names the scope it already used, so no route, key or answer changes (the guard half of the migration's precondition 2).

Review (voc-eval2/1), agreed: kind plumbing. First read as 7.316.00 at 023d3ae9c. Again here, on the carry at
0d60b9682 with the staged tree a37d6d19 (its follow-up cd994f2dc included), in a scratch tree equal to it. No route,
key or answer changes:
- **The readers.** Each changed reader (`radar_settings_key`, `scan_key`, `brand_state_key`, `load_settings`,
  `load_brand_list`, `get_raw_categories_config`, `get_configured_categories`, `categories_config`,
  `hidden_names_for`, the All and scan settings views, `BrandLabels.label`) renames its defaulted `scope` (or
  `workspace`) to a keyword-only `workspace` with no default. Its body uses it exactly as before.
- **The callers.** I read every changed call outside the tests. Each passes the value it passed before, now by
  keyword. A call that relied on the default now says `workspace=None`: the briefing's providers and cards, the
  processor's brand label, `RADAR_VERSION_KEY`. The one `workspace=scope` to `workspace=workspace` in
  `categories_config` is its own parameter's rename.
- **The dry run's precondition 2** stays declared (`family_forms`), proved by `radar_store.store_item` taking no
  workspace yet. That changes nothing a deployment runs.
- **Its tests.**
  - The three registered are accepted, each red on a product break (a default put back on the brand labels and on
    the brand list, a defaulted `scope` back on Radar's settings), then green 3x, at this carry.
  - A fourth, `test_the_readers_modules_are_guarded[shared.api]`, was REJECTED on 023d3ae9c
    (`pytest-dd7599acb5fa.reject-1.md`, kept here): it checked a test file's constant, `GUARDED`, so no product break
    could turn it red. The author's follow-up, cd994f2dc, removed it and its registration (never accepted). The keyword
    guard is the test that holds the callers.
