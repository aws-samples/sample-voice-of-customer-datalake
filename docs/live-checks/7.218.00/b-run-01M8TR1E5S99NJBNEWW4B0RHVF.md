# Live checks of 7.218.00 on b- (2026-12-02)

- Deployment: b- (the b- site, us-west-2) at origin/voc-multiplayer f3f39985c (7.218.00;
  the operator's deploy tree, clean tree). New since da96bb6c4:
  - 7.216.00: a mapper's notes go under its task's package;
  - 7.217.00 and 7.217.01: tests and gate only;
  - 7.218.00: a rewording of a kept claim is listed beside it, never flagged.
- Stacks (CloudFormation, UTC): b-VocCoreStack 06:31:25Z, b-VocIngestionStack 06:32:23Z, b-VocProcessingStack
  06:33:47Z, b-VocApiStack 06:39:41Z, all UPDATE_COMPLETE. APP_VERSION reads 7.218.0. b-voc-engineering-runtime was
  updated 06:37:59Z.
- Run window: 06:44:27Z (helper start; e2e users enabled 06:45Z) to 07:05:50Z (disabled). Metrics read over 06:31Z
  to 07:05Z.
- Caller: e2e-admin only, through /login and the product's routes. **One write: the Understand run** (and its
  drafts). Nothing was approved, rejected or stopped, and no button was clicked except document tabs (a view).
- Helper: the operator's live-check helper (RUN_TAG live-7218). The inventory now reads 7.218.00's marks. v7's
  documents are in step2-v7-docs.txt. Repository files were read at the run's commit from GitHub (public, read only).

## Results

| # | Check | Result | Evidence |
|---|-------|--------|----------|
| 1 | Smoke and the v7218 images | **PASS** | Signed in through /login. `/`, `/projects` and `/admin`: document 200, 0 console errors, 0 page errors, 0 API 4xx/5xx. **Since 06:31Z, each of the 91 b- functions: Errors 0, Throttles 0** (363 invocations over 31 functions). API Gateway 5XX 0. 0 error lines in the invoked functions' logs (the CDK custom-resource providers have no log group, as before). **The four runtimes:** READY at version 16 (updated 06:37Z), each DEFAULT endpoint live at 16: **python** → `sha256:b097a580757af9807d46bd496fa093d293ec44b9f3cc207036a43eecdef6bebb`; **node** → `sha256:ab9ed96b93477565e1e271fdfbae830cafbbb9126beef76a72b9f86d6ab2f1d3`; **java** → `sha256:ead0ea23ad3c5458feb24113ddee7a23aa6783847192f353e4fc3e7b87b263b5`; **rust** → `sha256:2640f9c2ad35b4215d204b3be65ca0953978bbc3e04cbdfe2c12bb55d7c766ed`. Each equals its ECR tag `v7218-<lang>` (pushed 06:27Z to 06:29Z UTC). |
| 2a | **P2: both calculator and tests drafted** | **FAIL for this run, by another cause than 7.213's.** The 7.216.00 fix was not exercised. | **Run `01M8TR1E5S99NJBNEWW4B0RHVF`** (wf_2672ae78aa49 revision 2, commit 8d771120786055a756fa876e6550ecd00562f195, python), started 06:45Z, **waits at `flow:approval` since 06:49:40Z, not stopped.** **What happened:** the coordinator listed the root (`calculator/`, `tests/`, …), then called **`fan_out` with `shards: ["calculator"]`** alone (`STEP#map#fan_out`, 06:47:18Z). It launched **one** mapper with `paths: ["calculator", "tests"]` and "Read the calculator package … and its tests". So there was no tests shard and no tests mapper. The run's end drafted 1 package (`KPACKRUN#…`: packages [calculator]). **Outcome per package:** **calculator v7 drafted**. **tests: no draft**: it was never fanned out, so 7.216.00's report of an undrafted fanned-out package does not apply. The one mapper labelled all 10 notes `calculator` (none named `.`), so 7.216.00's re-attribution was not exercised either. **3 of its notes, on test strategy, cite only `tests/test_ops.py`**: outside calculator, so they were dropped from calculator's draft, and calculator v7's test strategy stays v1's (empty). Nothing reports these 3. This is the coordinator model's choice (earlier runs fanned out both): the map step trusts the coordinator's list of packages. |
| 2b | **P3: rewordings listed, not flagged** | **PASS** | **calculator v7** (base v1, 06:49:43Z): **0 flags** (`pack.json` `flagged: []`), and **3 entries in `reworded`**, each rendered under "## Said again in other words by this refresh (not applied)" with its check line ("_Check that the two say the same. The kept claim stands; to use the new wording instead, edit the kept claim to it._") and "(in other words: "<the kept claim>")" with both claims' citations: **(1) architecture, package purpose:** kept "calculator is a small sandbox package that the VoC engineering agents practise on, offering four arithmetic operations and a percentage helper." `[__init__.py:1, ops.py:1]`; new "calculator is a small sandbox package for the VoC engineering agents; its public API is re-exported from ops.py." `[__init__.py:1, __init__.py:2]`. **(2) architecture, public api:** kept "The public API is exported from calculator/__init__.py: add, subtract, multiply, divide and percent_of, listed in __all__." `[__init__.py:2, :4]`; new "The package exports add, subtract, multiply, divide and percent_of via __all__; these are the public functions." `[__init__.py:2, :4]`. **(3) conventions, percent_of semantics:** kept "percent_of(pct, value) returns value * pct / 100, so percent_of(15, 200) == 30; the docstring gives this example." `[ops.py:24, :25]`; new "percent_of(pct, value) returns value * pct / 100, documented by the example percent_of(15, 200) == 30." `[ops.py:19, :20, :21]`. The kept claims stand in each body. **No "contradicts" flag remains** (0 on the page, 0 in `pack.json`). The divide validation case did not come up: no same-subject refreshed claim, so v1's "error handling" is listed dropped, as in v6. |
| 2c | Kept and dropped | **PASS** on calculator v7. tests: **no new draft** to check | v7's learned-again documents keep v1's claims where the refresh spoke on their subject, and list the rest under "## Dropped since version 1: not found again by this refresh" with citations. **Architecture** dropped *module layout*. **Conventions** dropped *divide by zero* (restated as v7's *zero division*), *error handling* and *type hints*. **Review guide** dropped three claims (restated as one, *divide operator mismatch*). Test strategy, CI, glossary and how-we-work are as v1's. They are empty in v1, so there is no "Kept from version" line (as designed). **The page** (`/agents/setup/understand`, read only; the net blocked 0): calculator "v7 · Draft" (shown), then "v6 · Draft", "v5–v2 · Rejected", "v1 · Approved", with **"Approve v7" and "Reject v7"**. tests "v5 · Draft" with "Approve v5" and "Reject v5". Architecture shows the reworded section, 2 "(in other words:" and 1 dropped; conventions shows the reworded section, 1 and 1. 0 "Flagged", 0 "contradicts". 0 API errors, 0 console errors. The Tenets step shows "v5 · Draft" with "Accept v5" and "Reject". None was clicked. screens/2-calculator-v7-architecture.png, 2-calculator-v7-conventions.png, 4-tenets-at-approval.png |
| 2d | The run's other drafts | Recorded | **Tenets v5** (base v1, this run, 06:49:42Z, 5 tenets): T1–T5 kept under their ids and marked changed, no new tenet. Summary: "Kept the five accepted tenets T1 to T5 under their ids…". `TENETSRUN#01M8TR1E…` (v5) was written. Runtime log: "a run's flow waits at a person" (06:49:40Z), then "engineering tenets: a draft recorded" (06:49:42Z, version 5), then "engineering pack: drafts recorded" (06:49:43Z, drafted 1, unreadable 0, empty 0, failed [], left 0). No ERROR line. |
| 3 | Window, users | **PASS** | Since 06:31Z: Errors 0, Throttles 0 (above). NumberOfMessagesSent 0, and the queues identical before and after (b-voc-api-async-failures 1, the known message, untouched). **AgentCore** b_voc_eng_*: 118 invocations, 6 sessions, Errors, SystemErrors, UserErrors and Throttles 0. **No alarm in ALARM** in the account. The one state change was another application's alarm, ALARM → OK at 06:31:34Z. **Users:** `e2e-users.sh disable` exited 0 and removed the env file. Cognito: e2e-admin and e2e-viewer Enabled=False (CONFIRMED). The live-check helper's saved session was deleted. |

**A finding: calculator v7's refreshed citations are off.** At the run's commit,
calculator/ops.py has divide's docstring at line 17, the zero check at 18–19, `return a // b` at 20, and percent_of
at 23–25 (read from GitHub). v1's citations match the file; so do v6's (functions at 4/8/12/16/23, the zero check at
18–19, the docstring and return at 17/20). v7's do not:
- *zero division* cites ops.py:13, 15 and 16 (multiply's return, a blank line, divide's def), not 18–19;
- the percent_of rewording cites 19–21, not 23–25;
- *docstrings* cites 10, 14, 20, 4 and 7, not 17 and 24;
- *divide operator mismatch* cites 14 and 17, not 17 and 20.

The approval step checks no citation (7.210.00: the run's end has no file list), so these pass unmarked. A citation check at the approval-step draft, or the mapper's line numbering, is worth a look.

## Cost

- **The run: $0.2834** (overview `cost_usd` 0.283362, settled). Claude Haiku 5.5: 88,940 in, 6,440 out. Claude
  Sonnet 5.5: 104,996 in, 1,306 out. 424 microVM seconds. **December's engineering spend went from $0.6767 to
  $0.9601** (this run only). The $3 guard was not needed.

## Failures and log excerpts

None in b-'s functions. P2's FAIL is a product finding for this run, not a route failure.
