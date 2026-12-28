/**
 * @fileoverview Audit: the assistant launcher can never cover a form's primary
 * save / submit action (3.00.00 R3).
 *
 * R3: at 390 px the launcher covered the full-width "Save Changes" on /company,
 * because that row was a plain div: the launcher only keeps clear of rows that
 * register as a `StickyActionBar`. This test scans every non-dialog module
 * under `pages/` and `components/` that renders a primary button and requires
 * it to be classified:
 *
 * - `REGISTERED`: its primary save / submit row is a `StickyActionBar` (or the
 *   shared `SaveRow`, which is one) — and the source must show it;
 * - `EXEMPT`: why its primary button is not a form's save row (page-header and
 *   toolbar actions, empty-state CTAs, per-item list controls, pages outside
 *   the layout that have no launcher).
 *
 * Dialogs are out of scope: ModalShell paints over the launcher. A new module
 * with a primary button fails here until someone decides which list it is in.
 */
import { describe, expect, it } from 'vitest'

const sources = import.meta.glob(
  ['../../pages/**/*.tsx', '../**/*.tsx', '!../../**/*.test.tsx', '!../../**/*fixtures*.tsx'],
  { query: '?raw', import: 'default', eager: true },
)

/** Module name (file name without extension) → where its primary save / submit row is registered. */
const REGISTERED: Readonly<Record<string, string>> = {
  ContextParts: 'SaveRow — Company vision/objectives, design system, design tokens, Account objectives',
  AgentDetail: 'the config Save bar',
  PasswordSection: 'Account → Change password',
  MintTokenForm: 'Connect → Create token',
  OAuthConsent: 'MCP sign-in consent → Approve / Deny',
  MemoryImports: 'Memory → Import',
  SourceCardSections: 'Administration → Sources → Source settings → a source → Save to Secrets Manager',
  ReprocessPanel: 'Administration → Taxonomy → Categories → Start reprocess',
  InlineEditActions: 'Feedback detail / card → Change category, Edit tags & dimensions → Save (CategoryChangeControl, DimensionsEditControl)',
  DraftSaveBar: 'Administration → Taxonomy → Dimensions / Privacy & access → Source policies → Save',
  RowCompositionPanel: 'Prioritization → row composition → Save',
  FocusGroupsTab: 'Project → Focus groups → Start focus group (7.64.00), the setup form\'s footer row',
  ResearchNotes: 'Project → personas → Add note',
  DecisionForm: 'Project → Decisions → Save decision',
  RadarSection: 'Administration → Sources → Radar → Save',
  RadarBrandsEditor: 'Administration → Sources → Radar → Save brands',
  // (7.615.00: the Radar's Exa and the Kiro CLI cards' Save key, one shared write-only key form)
  SecretKeyForm: 'Administration → Sources → Radar → Exa, and Engineering agents → Kiro CLI → Save key',
  ParticipantSettingsCard: 'Administration → Privacy & access → Boards → Participant email → Save',
  CompanyDomainsCard: 'Administration → Privacy & access → Boards → Company domains → Save domains',
  BoardEditor: 'Administration → Privacy & access → Boards → board editor → Save board',
  DefaultThemeCard: 'Administration → General → Default theme → Save',
  BrandEditorCard: 'Administration → General → Brand → Save; Workspace settings → Brand → Save; Administration → Workspaces → Deployment brand → Save',
  SaveBar: 'the document surface\'s own save row (components/Document/surface): Discard and Save',
  TenetsReview: 'Agent orchestration → Setup guide → Tenets: a version\'s reason, then Reject or Accept',
  RoleModelSetting: 'Agents → Registry → a role\'s card → Model → Save model (7.58.00)',
  UploadStep: 'Data sources → Import a file → Upload: Continue (7.67.00)',
  MapStep: 'Data sources → Import a file → Columns: Back and Continue (7.67.00)',
  ConfirmStep: 'Data sources → Import a file → Confirm: Back and Start import (7.67.00)',
  ProductGapsPanel: 'Project → Product → Questions → Type answers: Save answers and Cancel (7.104.00)',
  ProductProposalReview: 'Project → Product → the proposal\'s review: Accept selected, Accept all proposed and Dismiss (7.104.00)',
}

/** Module name → why its primary button is not a form's save / submit row. */
const EXEMPT: Readonly<Record<string, string>> = {
  CategoryGeneratePanel: 'Generate categories sits at the top of the Categories tab, above the list (saves are automatic)',
  ProductExtractPanel: 'Project → Product → Sources: Extract product description, the card\'s foot, starts a background job at once; no form, nothing left unsaved (7.104.00)',
  PrototypeRenderer: 'the submit lives inside the sandboxed prototype preview, not the app page',
  DocumentToolbar: 'Share is the document page\'s toolbar action (it opens the review link dialog), not a form\'s save row',
  GoHomeLink: 'error-state navigation link, centred in the page',
  AddMemberForm: 'Members → Add a member: a one-line add form (email, role, Add) above the list, nothing left unsaved',
  CreateWorkspaceForm: 'Administration → Workspaces: a two-field create form above the list, nothing left unsaved; also the workspace gate\'s picker (7.104.00), outside the layout: no launcher',
  WorkspaceExportCard: 'Workspace settings → Export: Start an export and Download act at once on the server; no form, nothing left unsaved',
  ProposalReview: 'Revise from comments: per-change Accept and Accept all put text into the draft; the save is the page bar\'s own Save',
  BlankDocumentDraft: 'Documents → New PRD / PR/FAQ → Blank: Start writing sits right under the name being typed, at the top of the pane (Enter does the same); nothing else is left unsaved',
  McpJsonSnippets: 'Connect → mcp.json: the pressed client of a toggle group (aria-pressed) wears the primary style; nothing is saved',
  DataQualitySectionProfile: 'Data Explorer → Data quality: the pressed facet of a toggle group (aria-pressed) wears the primary style; nothing is saved',
  'RouteErrorBoundary/index': 'error-state retry, centred in the page',
  S3ImportExplorer: 'inline "create folder" control in the explorer toolbar',
  TimeRangeSelector: 'popover in the page header',
  UserAdmin: 'Create user is a page-header action',
  RunsTab: 'Run now heads the runs list',
  RunRequests: 'Agents → Runs → run requests: Confirm and Decline are each request\'s own controls in the list, nothing left unsaved',
  Agents: 'New automation is a page-header action',
  AutomationHeader: 'An automation page\'s one primary (its state\'s action: Set up, Enable, Resume, Run now) sits in its header beside its state chip; it acts at once or opens the Set up drawer, nothing left unsaved',
  AutomationRow: 'A setup guide step\'s one primary is its automation\'s row action (Set up, Enable…) beside the row\'s state; it acts at once or opens the Set up drawer, nothing left unsaved',
  GitHubAppPanel: 'Create the App on GitHub ends a two-field choice inside the Connect GitHub card, the page\'s one card while nothing is connected (it posts to github.com at once, nothing left unsaved)',
  DialFix: 'Set to AI-driven confirms one inline readiness fix inside the Set up dialog (it saves the caller\'s way of working at once, nothing left unsaved); the dialog\'s own save row is its footer',
  GitHubAppCreated: 'Install on GitHub is a link to github.com in the page\'s one card, under what was created; nothing to save',
  ContributeCard: 'Install the App on your fork is step 2\'s own action inside the Contribute card\'s steps (7.57.00: it opens the dialog, whose footer holds Continue), beside its status; nothing left unsaved',
  EngineeringRunLinks: 'Open the pull request on ‹upstream› is a link to GitHub\'s compare page in the run\'s outcome line (7.57.00), where the person clicks Create; nothing to save',
  SkillActions: 'Accept is one of a version\'s actions beside its status; it opens an approval card, whose footer holds the confirmation',
  SkillTemplateUpdate: 'Adopt as a proposal sits in the role\'s Template updated card, under the diff it adopts; it acts at once (a proposal an administrator accepts later), no form to save',
  SetupGuideEntry: 'Start the setup guide is the first visit\'s choice in the Engineering group\'s card on Automations, saved at once; nothing left unsaved',
  ReadyStep: 'Run on an issue now is the Ready to go step\'s action inside the step\'s card (it opens a confirmation dialog); nothing left unsaved',
  WorkflowPage: 'Start a run is a page-header action beside the title (it opens a dialog)',
  EditorParts: 'the flow editor\'s Save sits in its toolbar above the canvas, top of the page, next to Save as (7.52.00 C2)',
  KnowledgeReview: 'Approve a knowledge pack version is the one action of its review card in the setup guide, nothing typed left unsaved',
  RegistryPage: 'Create from a skill heads the Registry\'s list (it opens the Create card sheet)',
  RunGiveGo: 'Give the go sits in a run\'s header beside its control bar (G174): one click, sent at once; no form, nothing left unsaved',
  SteerComposer: 'Send is the run workspace thread\'s composer, under the session pane it steers (a message to the orchestrator, not a form\'s save row)',
  RunDecisionForm: 'Make the decision sits in the decision card at the top of the selected run, above the graph, left-aligned',
  AddPasskeyButton: 'a one-action card button (the passkey offer above the page, Account → Passkey), no form to save',
  EndpointCard: 'Download skill is a card action at the top of Connect',
  Dashboard: 'header action',
  DashboardEmptyState: 'empty-state CTA, centred',
  DashboardWindowEmpty: 'empty-state CTA, centred',
  CompanyContextSection: 'empty-state CTA ("Not set yet" → start writing) that opens the editor; the editor\'s own save row is the action bar',
  DataExplorer: 'New file is a page-header action',
  FeedbackForms: 'header New form and the empty-state CTA',
  SaveButtons: 'the forms builder\'s Save / Publish: in the page header from sm, and on a phone in BuilderActionBar, a StickyActionBar at the end of the builder after the tab\'s content (only while a button shows)',
  linkParts: 'the new form\'s "Save the form to get its links" empty state on Test, Share and Hidden fields: a centred CTA (with why it is off); the builder\'s save row is its header and BuilderActionBar',
  DescribePanel:'Draft it ends the "Describe your form" panel at the top of the picker (it starts an AI draft; nothing to save)',
  DescribeExamples: 'Replace answers the inline "Replace your description?" question, beside Keep mine',
  TemplatePreview: 'Use this template ends the picker\'s preview panel (it opens the builder; nothing to save)',
  PasteOptions: 'Add N options ends the choice editor\'s inline paste box, one of the question\'s fields',
  ResultsFilterBar: 'Add filter ends the Results filter bar\'s inline hidden-field filter',
  HiddenFieldEditor: 'Add / Save end the inline hidden-field row of the table (the form saves with its header\'s Save)',
  Notice: 'a notice\'s one action: the empty-state CTA (Feedback Forms → Create form) or a banner\'s fix (a disabled form\'s Enable), never a form\'s save row',
  BoardList: 'New board heads the Boards list card (it opens a dialog)',
  OnboardingBuddy: 'navigation links inside the onboarding card',
  BriefCardItem: 'per-card act buttons on Home, one card among many in the brief list',
  AgentDecisionCards: 'per-card navigation link to the agent\'s runs, at the top of Home, one card per waiting agent',
  BriefSettings: 'Subscribe sits inside the subscribe card (Home while not subscribed, and atop Account → Morning brief), left-aligned; settings save per control',
  LoginSharedComponents: '/login is outside the layout: no launcher',
  BallotForm: '/vote is outside the layout: no launcher',
  MemoryList: 'Add memory (opens a dialog) and Merge head the list, in its toolbar',
  MemoryReview: 'per-conflict Apply, one of many in the review list',
  MemoryEditor: 'inline Save inside one memory card, one of many in the memory list',
  PrioritizationHeader: 'Save sits in the page header',
  RoomVotePanel: 'Open room vote is a per-row control in the expanded row',
  WalkthroughEditor: 'Save as a new version ends the walkthrough editor\'s side panel beside the prototype preview, inside the panel\'s own scroll, not the page\'s form',
  PrototypeDraftBanner: 'Apply as vN sits in the draft banner at the top of the prototype pane, above the preview, left-aligned; no form to save',
  DecisionsTab: 'New decision is a tab-header action',
  DecisionCard: 'per-decision Draft PR/FAQ, one of many in the decision list',
  OverviewTab: 'per-step card CTAs in the overview grid',
  PersonasTab: 'Generate personas is a tab-header action',
  ProductTabHeader: 'Fill with AI assistant is a page-header action (it opens the assistant; the form autosaves per field)',
  Scrapers: 'New source is a page-header action',
  SettingsSections: 'Administration Save Changes sits in the page header',
  InviteSection: 'inside the project sharing dialog',
  AiModelSurfaceRow: 'per-surface Save in each AI-model row, one of many in the card list',
  Participants: 'New ask is a page-header action (it opens the composer dialog)',
  ListsTab: 'per-list Open, one of many in the list cards (and the empty-state New list CTA)',
  ParticipantsTab: 'Ask for feedback is a tab-header action (it opens the composer dialog)',
  Unsubscribe: 'public page outside the layout: its one button is the whole page',
  FeatureBoard: 'New request is a page-header action (it opens a dialog)',
  AddSupportForm: 'rendered only inside the feature-request detail dialog (RequestDetailModal)',
  AppEditorForm: 'rendered only inside the data source dialog (PluginConfigModal): one app or review page form',
  EditFormActions: 'the request / support edit forms\' Cancel / Save, rendered only inside the feature-request detail dialog (RequestDetailModal, SupportRow)',
  PersonModal: 'a dialog: its ModalShell is in Participants/DetailModalFrame, so this module never names it',
  PromotePanel: 'admin Promote, rendered only inside the feature-request detail dialog',
  BoardLogin: '/board/login is outside the layout: no launcher',
  FeedbackTypeBackfill: 'Classify review types is a card action in the built-in feedback_type card; it opens a confirm dialog that starts a job, no form to save',
  DocumentComments: 'the Comment button floats next to the selected text in the document, not a form row',
  CommentComposer: 'inline Post in the margin beside one thread or selection, one of many in the comment rail',
  ReferenceDesignPreview: 'per-reference Use as design system, one of many in the references list (it only loads a draft)',
  DocumentActionsBar: 'the canvas\'s Save and Discard register themselves as an action bar (useRegisterActionBar) and pin to the bottom on a phone while dirty',
  Library: 'Upload heads the Documents Library page (7.62.00; it opens the upload sheet), not a form\'s save row',
  ItemEditor: 'a library item\'s Save, rendered only inside the Library\'s preview drawer (PreviewDrawer.tsx, a SideSheet over the launcher)',
  MicroFeedback: 'the in-app micro-feedback\'s Send (7.66.00): one short answer in a card under the result it is about, not a form\'s save row',
  RolePlaybook: 'each playbook step\'s link to its screen (7.66.00), one of many in the checklist (per-item controls)',
  ImportWizardPrompt: 'Import a file is the empty Home\'s card link to the import wizard (7.67.00), nothing to save',
  InsightsStep: 'Open the dashboard is a link that ends the import wizard\'s First insights (7.67.00), after the import has run; nothing left unsaved',
  TrialPackResult: 'Open the import wizard in ‹name› is rendered only inside the Create trial dialog (CreateTrialDialog, a ModalShell), after the trial is made',
  ValidationTab: 'Save criteria, Save the card and Write the report each end their own card of the Validate tab (7.68.00), left-aligned in the card, one of several cards',
  LeadershipFilters: 'Leadership → Group by: the pressed grain of a toggle group (aria-pressed) wears the primary style (7.70.00); nothing is saved',
  ScrapersHeaderActions: 'New source is the Data sources page header\'s action (8.00.00), beside Refresh or its More menu; it opens the source picker, nothing to save',
  AgentMemoryItem: 'Approve and Save act on one memory of the list on Agents → Skills (8.00.00, G204): per-item controls inside its row',
  erasureResolution: 'Resolve with a reason acts on one erasure job of the jobs list (8.00.00), inside that job\'s row: a per-item control',
  RunCapsRaise: 'Raise caps is a banner above an engineering run\'s header while the run waits at its cap (8.00.00, G204), at the top of the page, never its foot',
  DailyLimitSection: 'Save cap and Back to the default end the Daily responses card of a form\'s Settings tab (8.00.00), left-aligned in the card, one of several cards; the change is immediate, apart from the form\'s own draft',
}

// (a SideSheet is a ModalShell too: its footer sits over the launcher)
const isDialog = (text: string): boolean => /ModalShell|dialog-footer|<SideSheet\b/.test(text)
/** File name without extension; an `index` file is named by its folder (`RouteErrorBoundary/index`). */
const moduleName = (path: string): string => {
  const [folder = '', file = ''] = path.replace(/\.tsx$/, '').split('/').slice(-2)
  return file === 'index' ? `${folder}/index` : file
}

const withPrimary = Object.entries(sources)
  .filter((entry): entry is [string, string] => typeof entry[1] === 'string')
  .filter(([path, text]) => text.includes('btn-primary') && !isDialog(text) && !path.includes('/assistant/'))

describe('primary save / submit rows are registered action bars (R3)', () => {
  it('scans the app (not vacuous)', () => {
    expect(withPrimary.length).toBeGreaterThan(30)
    expect(withPrimary.map(([path]) => moduleName(path))).toStrictEqual(expect.arrayContaining(['ContextParts', 'PasswordSection']))
  })

  it.each(withPrimary.map(([path, text]) => [moduleName(path), path, text]))('%s is classified', (name, path) => {
    const registered = Object.hasOwn(REGISTERED, name)
    const exempt = Object.hasOwn(EXEMPT, name)
    expect(registered || exempt, `${path} renders a primary button: add it to REGISTERED (wrap its save row in StickyActionBar) or EXEMPT (say why)`).toBe(true)
    expect(registered && exempt, `${name} is in both lists`).toBe(false)
  })

  it.each(Object.keys(REGISTERED))('%s renders its save row in a StickyActionBar', (name) => {
    const match = withPrimary.find(([path]) => moduleName(path) === name)
    expect(match, `${name} is listed but no longer renders a primary button`).toBeDefined()
    expect(match?.[1]).toMatch(/<StickyActionBar\b/)
  })

  it('lists no module that is gone', () => {
    const names = new Set(withPrimary.map(([path]) => moduleName(path)))
    expect(Object.keys(EXEMPT).filter((name) => !names.has(name))).toStrictEqual([])
  })
})
