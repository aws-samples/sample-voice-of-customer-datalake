/**
 * The specs (tests/<name>.spec.ts) that model the dev mock as well as
 * production. Under `E2E_MOCK=1` playwright.config.ts runs only these, as the
 * admin (a spec may still skip what the mock cannot model, as `sharing` does);
 * the rest of the suite is production-only. The design track
 * (playwright.design.config.ts) has its own mock projects.
 *
 * The list alone, in a file of its own: the roadmap gate leaves this file out of
 * every registered test's digest (scripts/feature_gate/resolve.py MOCK_SPECS_FILE),
 * so a new spec here moves none; the gate still refuses a registered mock spec
 * that is not in it. Imported by env.ts (MOCK_SPECS, the testMatch).
 */
export const MOCK_SPEC_NAMES: readonly string[] = [
  'error-states', 'memory', 'connect', 'request-counts', 'prioritization-requests', 'modals', 'sharing',
  's2-workflow-rebuild', 'prioritization', 'account', 'in-page-tabs', 'i18n-smoke', 'network',
  'concurrency', 'auth-session', 'assistant-notifications', 'flows-matrix', 'prototype-enlarge',
  // 5.35 coverage (COVERAGE.md): the 5.00–5.34 features.
  'participants', 'participants-readers', 'unsubscribe', 'feature-requests', 'feedback-boards', 'board', 'product-interview', 'workflow-history', 'radar',
  'decisions', 'persona-avatars', 'surfaces',
  // Issue #411: CSV dataset re-upload updates (writes feedback, so mock only).
  'csv-dataset-update',
  // 6.12.00: the workspace picker, /workspace/{slug} and X-Workspace-Id (the mock's two workspaces; mock only).
  'workspaces',
  // 6.13.00: the platform console and the members page (creates workspaces and changes memberships; mock only).
  'workspace-admin',
  // 6.14.00: the two-workspace check (another workspace's id and address answer not-found; mock only).
  'cross-workspace',
  // The Library's project links before and after the projects' switch (its dev switch and workspaces; mock only).
  'library',
  // The every-tab walk (the owner's workspace-bounds proof): the mock's scoped tabs here, every tab live.
  'workspace-tabs',
  // 7.40.00: a workspace's life on a deployment (create … delete); it skips on the mock, whose side is workspace-admin.
  'workspace-lifecycle',
  // 6.05: the document canvas (needs the mock's read-only project; mock only until run on a deployment).
  'document-canvas',
  // The document canvas's accessibility and widths (mock only, as document-canvas).
  'document-canvas-a11y',
  // The Documents tab's list in its four sections (the mock project's fixed counts; mock only).
  'document-sections',
  // The canvas on 60,000- and 200,000-character documents (creates them; mock only, as the canvas spec).
  'document-canvas-perf',
  // The Prototype builder (docs/prototype-builder.md): Back to vN writes a version (mock only).
  'prototype-back',
  // Prototype drafts: Apply writes a version, Discard deletes a job (mock only).
  'prototype-draft',
  // The prototype Feedback view (builds two prototype versions; mock only).
  'prototype-feedback',
  // Incorporate (part 3): a draft from tester pins, Apply's marks and replies (mock only).
  'prototype-incorporate',
  // The guided walkthrough (part 1): starts once, replays, the editor saves a version (mock only).
  'prototype-walkthrough',
  // 7.55.00: Feedback Forms v2, the owner's test plan (the viewer's permission steps are production only).
  'feedback-forms-v2',
  // 7.104.00: the Product tab's sources, extract and review (production extracts only with E2E_PRODUCT_EXTRACT=1).
  'product-sources',
  // 7.122.00: Sources without a profile and the contact notice (the save changes a deployment's privacy default; mock only).
  'source-default-pii',
  // 7.133.00: the retention windows' platform row (changes a window, which deletes data on a deployment; mock only).
  'retention-windows',
  // 7.170.00: an erasure by email's prioritization ballots outcome in the panel (starts erasure jobs; mock only).
  'erasure-board-ballots',
  // 7.606.00: the erasure panels once moved into default (a whole source in default, an email the deployment's; starts
  // erasure jobs and sets the mock's switch; mock only).
  'erasure-panels-moved',
  // 7.182.00, the KB-1 P3: the setup guide's review steps done and who decided them by name (the mock's approvals;
  // mock only).
  'setup-guide-reviews',
  // 7.188.00: the erasure review list's uploads and stored copies, apart (the mock's seeded job; mock only).
  'erasure-review-copies',
  // 7.210.00: the knowledge review shows what a refresh kept and dropped (the mock's marked v2; mock only).
  'knowledge-refresh-marks',
  // The owner's 08:48: a knowledge-pack version rejected with a reason (writes a rejection; mock only).
  'knowledge-reject',
  // 7.218.00: a claim said again in other words is listed beside the kept one, never flagged (the mock's v2; mock only).
  'knowledge-reworded',
  // 7.607.00: a role's Registry card says its effort beside its model (the mock's shipped bundle; reads only).
  'registry-effort',
  'registry-model-choices',
  // A refused PRD / PR-FAQ start says why; the retry asks only for the refused type (starts jobs; mock only).
  'wizard-start-error',
  // (B) slice 3: a failed plan step pauses on its one retry, and Retry resumes the plan (the mock's failing plan; mock
  // only).
  'plan-retry',
  // (B) slice 4 part 3: a choosing step's result names its pick, the approved text and why (the mock's choosing plan;
  // mock only).
  'plan-choice',
  // 7.67.00: the import wizard, a review export and a survey export (writes feedback, which has no delete route; mock
  // only). Missing from this list until 7.239.00, so it ran in no run at all.
  'import-wizard',
  // The note on the pages showing the deployment's data in a workspace before the flip (the mock's workspaces; mock only).
  'deployment-data-notice',
  // An app connector's name its reviews could not be imported under is refused at Save (creates a connector; mock only).
  'connector-app-names',
  // 7.250.00: a feature request's Promote refused from a workspace other than default (the mock's workspaces; mock only).
  'promote-refused',
  // 7.448.00 (working): the participants' email settings saved from a workspace other than default are refused (the
  // mock's workspaces; mock only).
  'participant-settings-refused',
  // 7.268.00, 3h-S9: a token made in a workspace pins only that workspace's projects (the mock's two workspaces; mock
  // only).
  'connect-pin-workspace',
  // 7.272.00: the owner's request from a workspace that shares the deployment's data gets no plan card (mock only).
  'assistant-workspace-plan',
  // 7.309.00's first run on a deployment born on workspaces (the mock's `required` switch; no deployed stack is born
  // on workspaces yet, so mock only).
  'workspace-first-run',
  // 7.339.00, Radar's brand claims R3a: a workspace's source names only its own Radar brands (the mock's workspaces;
  // mock only).
  'radar-workspace-brands',
  // 7.488.00, a workspace's own Radar Exa key (the mock's workspaces; mock only).
  'radar-workspace-exa',
  // 7.455.00, the feedback boards' B2a: a workspace's boards are its own (the mock's workspaces; mock only).
  'boards-workspace',
  // 7.515.00: a workspace's public board, /board/{workspace}/{board} (the mock's fictional northwind-labs; mock only).
  'boards-public-workspace',
  // 7.458.00: Members → Category access, a workspace's admin sets a member's access there (the mock's workspaces;
  // mock only).
  'workspace-category-access',
  // 7.608.00: the workflow editor draws a flow's plan check as a gate (the seeded Feature builder flow; mock only).
  'workflow-plan-check',
  // 7.615.00: a workspace other than default clears one of its own sources (starts an erasure job; mock only).
  'workspace-source-erasure',
  // 7.614.00: the shared-data note after the projects' switch, and the delete dialog's last word (the mock's
  // workspaces, a delete; mock only).
  'workspace-says-what-holds',
  // 7.614.00 (native Fable): Fable greyed in the Registry and warned of in the Set up drawer until the account's data
  // retention reads aws_review (the mock's recorded mode, which it changes and puts back; mock only).
  'fable-retention-held',
  // 7.616.00: Use Fable for the judgement seats in the Registry, off by default; on, each seat's line follows the
  // account's data retention (the mock's setting and recorded mode, which it changes and puts back; mock only).
  'judgement-fable-setting',
  // 7.617.00 (W1c): a workspace with its own data lists and runs its own agents, each call naming it (the mock's
  // workspaces with `ownData`; mock only).
  'agents-own-workspace',
  // 7.617.00: an automation's page header on a phone keeps the name's line, its actions wrapping below (the mock's
  // seeded agent; mock only).
  'agent-header-phone',
  // 7.617.00 (priority 0): a prototype's live preview tall enough for a phone prototype on a desktop, at the five
  // widths (a prototype built through the mock's job; mock only).
  'prototype-frame-height',
  // 7.622.00: Remix Documents says the merge it runs, its persona step and summary; the research wizard's persona step
  // as the control (the mock project's personas and documents; reads only).
  'merge-wizard-states',
  // 7.627.00: a persona whose avatar couldn't be made says so, Regenerate for an editor, none for a viewer (the
  // mock project's persona, its avatar regenerated; mock only).
  'persona-avatar-not-made',
  // 7.627.00 (the owner's item 7): a persona interview card's header row inside the card at the list's narrowest
  // width and on a phone (the project read given two interviews; mock only).
  'document-card-row',
  // 7.627.00 (the owner's item 6): every section's New the same menu, whole and above the sidebar at 1280 and 1920
  // (the mock project's documents tab; reads only).
  'section-new-menu',
]
