---
item: 7.606.00
test: voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review)
digest: 1c5dd802ee524cb8ee4c080d77e57232a55e0582d225e3822d0994cae933ed08
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: false
  real_path: false
  fails_on_break: false
  not_tautology: false
  stable_3x: false
  runs_in_gate: false
---

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasurePanels.moved.test.tsx -t '^SourceErasurePanel once moved > names default'"'"'s sources by default'"'"'s profiles, and warns by default'"'"'s schedule, from acme \(7\.606\.00'"'"'s review\)$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Reasons

1. **The test no longer exists under this id.** On voc-mp-work (2038bc33e with 7.615.00 applied, unstaged),
   `feature_gate.py check` says no test `SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review)` runs in its file, so nothing can run under this id and every check
   is false.
2. **The rule it pinned changed by the owner's answer of 12-18 07:35, through the Mac VoC's 07:24: "yes only in the workspace not in default": a workspace other than default now clears one whole source of its own, and default's whole source is started from inside default (7.615.00, voc-mp-d's d382c9b20 and d7510bee3).** The test is renamed by 7.615.00 to "SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule (7.606.00's review)": "from acme" dropped, as default's panel is now started from inside default.
3. **For voc-lead:** this id is left for `review-change --retire` (voc-lead's 16:08), as the gate has no rename.
   Its earlier record (vitest-c7be7eef2eca.md, voc-eval2/1) stands as it was.
