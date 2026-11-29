---
item: 7.181.01
change: exemption all no-behaviour 541bd87195f2
proposed_by: voc-lead-3h/gate-g3
reviewer: voc-eval/86
sha: bbd5775da
tree: bb6ca413f5d51cb29f16d92393803bbbe61c5cfc
---

## Reasons

Agreed. The staged change against bbd5775da touches no product root: the gate's `scripts/feature_gate/verdict.py`
(`OPERATOR_FOLDERS` under voc-datalake/scripts/ and `OPERATOR_FILES`, the bundle import's entry point, join the product
roots; the refusal names them), its `test/test_verdict.py`, docs/feature-tests/README.md, the CHANGELOG, the versions
and the stack baseline's version hashes. So no product suite has anything to run.

I checked it in a scratch tree holding the staged `scripts/`. `test_verdict.py` was 105 passed. Each of eight breaks
turned a named case red:
- an operator folder dropped (`projects`; `workspaces`): its real file's case;
- the whole of voc-datalake/scripts/ let in: the eight cases that must stay out (project-export.py, ops/log_sweep.py,
  mutmut_run.py, mcp_gate.py, generate-baseline.ts, evals/, capacity/, projectsx/);
- the test and fixture folders let in under scripts/: `projects/test/support.py` and `retention/fixtures/a.json`;
- the folder match without its trailing slash: the `projectsx/` case;
- `OPERATOR_FILES` not consulted: the `project-import.py` case;
- `project-export.py` let in as a file: its case;
- `ops` put back among the folders: the `ops/log_sweep.py` case.

Restored byte for byte, the file was 105 passed again. The three follow-ups of my first review (folders no case named,
a test folder's support file, the bundle import outside the root) are each pinned now, and the exemption's reason
names the tests I ran (one real file per operator folder among them).

(The first review of this exemption, at tree 850797ba as d12843705000, found the follow-ups; this record replaces it
for the re-proposed exemption.)
