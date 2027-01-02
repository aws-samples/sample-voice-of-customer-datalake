// Project, product-context and prioritization wire types, split out of
// api/types.ts to keep that file under the max-lines gate.
//
// Still in types.ts, because something reads them from that path:
//  * `ProductDocStatus` — a Python lockstep test
//    (product_doc_extractor/test/test_status_lockstep.py) parses that file;
//    `KnownProjectDocumentType` stays beside it;
//  * `ProjectDocument`, `PrioritizationScore`, `PrioritizationBallotEdit` —
//    imported from there by pages/Prioritization/prioritizationUtils.ts.
import type { VoiceId } from '@stream/voice/protocol'
import type { ErasedEvidence } from './erasedEvidence'
import type { ProjectMethodology } from './methodologySchema'
import type { PersonaEvidenceMarker } from './personaEvidenceMarker'
import type { ProductDocStatus, ProjectDocument } from './types'

export interface ProjectJob {
  success?: boolean
  job_id: string
  job_type: 'research' | 'generate_personas' | 'generate_prd' | 'generate_prfaq' | 'generate_product_report' | 'build_prototype' | 'draft_prototype' | 'merge_documents' | 'import_persona' | 'extract_product_description'
  status: 'pending' | 'running' | 'completed' | 'failed'
  progress: number
  current_step?: string
  created_at: string
  updated_at?: string
  completed_at?: string
  error?: string
  /**
   * A failed job's reason as a word, when its work gave one (7.104.00: an `extract_product_description` job's),
   * so the page can offer what fits: a retry at `xhigh` after `timed_out`.
   */
  error_code?: ProductExtractFailure
  result?: {
    document_id?: string
    /** An `extract_product_description` job's proposal (GET …/product-proposals/latest reads it). */
    proposal_id?: string
    persona_id?: string
    title?: string
    personas?: ProjectPersona[]
    /**
     * Document jobs (PRD / PR-FAQ) report how much of the corpus the model saw
     * at the top level of `result` (#231); persona jobs report it under
     * `metadata` below. Optional: older jobs and other job types omit them.
     */
    feedback_items_used?: number
    context_truncated?: boolean
    /**
     * How the generation was grounded (issue #231).
     *
     * `feedback_items_used` is the number of feedback records that actually
     * reached the model, which is smaller than `feedback_count` (the number
     * read from the data lake) whenever `context_truncated` is true. Reporting
     * only the count read would overstate the evidence behind the result
     * exactly when the corpus was too large to fit. `fetch_limit_reached` is a
     * separate loss: `feedback_count` is itself bounded by `fetch_limit`, so
     * records the filters matched beyond it were never read at all.
     *
     * Read through `parseJobGrounding` (api/jobGroundingSchema.ts), never
     * directly: these arrive from a DynamoDB job record, so the declared types
     * are what the API intends, not what the wire guarantees.
     */
    metadata?: {
      feedback_count?: number
      feedback_items_used?: number
      context_truncated?: boolean
      fetch_limit_reached?: boolean
      fetch_limit?: number
    }
  }
}

export interface ProjectPersona {
  persona_id: string
  name: string
  tagline: string
  created_at: string
  confidence?: 'high' | 'medium' | 'low'
  feedback_count?: number
  avatar_url?: string
  /** Its avatar could not be made (7.627.00): the detail says so and offers Regenerate. */
  avatar_failed?: boolean
  avatar_prompt?: string
  // Section 1: Identity & Demographics
  identity?: {
    age_range?: string
    location?: string
    occupation?: string
    income_bracket?: string
    education?: string
    family_status?: string
    bio?: string
  }
  // Section 2: Goals & Motivations
  goals_motivations?: {
    primary_goal?: string
    secondary_goals?: string[]
    success_definition?: string
    underlying_motivations?: string[]
  }
  // Section 3: Pain Points & Frustrations
  pain_points?: {
    current_challenges?: string[]
    blockers?: string[]
    workarounds?: string[]
    emotional_impact?: string
  }
  // Section 4: Behaviors & Habits
  behaviors?: {
    current_solutions?: string[]
    tools_used?: string[]
    activity_frequency?: string
    tech_savviness?: string
    decision_style?: string
  }
  // Section 5: Context & Environment
  context_environment?: {
    usage_context?: string
    devices?: string[]
    time_constraints?: string
    social_context?: string
    influencers?: string[]
  }
  // Section 6: Representative Quotes
  quotes?: Array<{
    text: string;
    context?: string
  }>
  // Section 7: Scenario/User Story
  scenario?: {
    title?: string
    narrative?: string
    trigger?: string
    outcome?: string
  }
  // Section 8: Research Notes
  research_notes?: Array<string | {
    note_id?: string;
    text: string;
    author?: string;
    created_at?: string;
    tags?: string[]
  }>
  // Metadata
  supporting_evidence?: string[]
  source_breakdown?: Record<string, number>
  /**
   * The corpus: ids of the reviews the persona-writing step read, in prompt order
   * (at most 500, #236). Ids only; an erased review reads as unavailable. Absent on
   * older, imported and hand-made personas. (`source_feedback_ids`, the first 20
   * fetched, is display-only and deliberately not declared here.)
   */
  input_feedback_ids?: string[]
  /**
   * The reviews its `supporting_evidence` cites ("Review #N" resolved to ids at generation,
   * #429), a subset of `input_feedback_ids` in first-cited order. Absent on older personas.
   */
  evidence_feedback_ids?: string[]
  /** Cited reviews or board requests later erased under a legal basis (api/erasedEvidence.ts): the count only, never content. */
  erased_evidence?: ErasedEvidence
  /** A replace regeneration keeps a protected persona (#429). Absent = unprotected. */
  protected?: boolean
  /**
   * Set on a persona copied from the company library or another project (a copy, never a
   * link; research notes are never copied). Replaced, not chained, on a copy of a copy.
   */
  copied_from?: PersonaCopiedFrom
  /** An imported persona's input kind (`text` / `image`). */
  imported_from?: string
  /** Set on an imported or copied persona: how many reviews stand behind it (0 = none). */
  evidence?: PersonaEvidenceMarker
  /** The voice it speaks with when talked to (7.69.00, the voice personas); absent or null = the default pick. */
  voice_id?: VoiceId | null
}

/** Where a copied persona came from (`copied_from` on the persona row). */
export interface PersonaCopiedFrom {
  scope: 'project' | 'company'
  /** Only when `scope` is `project`. */
  project_id?: string
  project_name?: string
  persona_id: string
  copied_at: string
  copied_by?: string
}

export type ProductLifecycleState = '' | 'idea' | 'mvp' | 'beta' | 'ga' | 'mature'

export interface ProductContext {
  product_name: string
  one_liner: string
  /** "What the product does" (7.104.00): proposed by an extract from the sources, written only when accepted or typed. */
  product_summary: string
  target_users: string
  problem_solved: string
  current_state: ProductLifecycleState
  // The following are free-text comments — multi-line strings, not arrays.
  key_features: string
  differentiators: string
  known_limitations: string
  non_goals: string
  success_metrics: string
  free_form_notes: string
  updated_at?: string
}

/** A product-context field: every member of `ProductContext` but the server's `updated_at`. */
export type ProductContextField = Exclude<keyof ProductContext, 'updated_at'>

/** A product source's kind (`source_kind`): an uploaded file (every row from before 7.104.00), a link, or interview answers. */
type ProductSourceKind = 'file' | 'url' | 'interview'

/** How an interview source's answers were given (`interview_mode`). */
type ProductInterviewMode = 'typed' | 'voice'

/**
 * A product source as GET /projects/{id}/product-docs lists it (and every source route answers it as `doc`).
 * Since 7.104.00 every source carries all of its fields: those that do not apply to its kind are null.
 */
export interface ProductDoc {
  doc_id: string
  filename: string
  content_type: string
  size_bytes: number
  status: ProductDocStatus
  error: string | null
  extracted_chars: number
  created_at: string
  source_kind: ProductSourceKind
  /** Its text reads like instructions to a model: it is read as data only, never refused. */
  injection_flag: boolean
  /** How its text was read: its own text (`text`) or by a model (`model`: a scanned PDF, an image); null until read. */
  method: 'text' | 'model' | null
  /** A PDF's or PPTX's pages (slides). */
  pages: number | null
  /** Its text was cut at the reading's cap. */
  truncated: boolean
  /** A link: the URL added, the URL it ended at after redirects, the page's title (for display only). */
  url: string | null
  final_url: string | null
  title: string | null
  interview_mode: ProductInterviewMode | null
}

/** POST …/product-docs/upload-url. `sha256` (hex): a PDF's, DOCX's or PPTX's digest, which their reading checks. */
export interface ProductDocUploadBody {
  filename: string
  content_type: string
  size_bytes: number
  sha256?: string
}

/** One answer of POST …/product-docs/answers (at most 12, each answer at most 2,000 characters). */
interface ProductInterviewAnswer {
  field: ProductContextField
  question: string
  answer: string
}

/** POST …/product-docs/answers: typed answers, saved as one `interview` source; `proposal_id` names the questions' proposal. */
export interface ProductAnswersBody {
  proposal_id?: string
  mode: 'typed'
  answers: ProductInterviewAnswer[]
}

/** An extract's effort: `max`, or `xhigh` when the person retries one that timed out. */
export type ProductExtractEffort = 'max' | 'xhigh'

/** POST /projects/{id}/product-extract, which answers 202 `{job_id}` (an `extract_product_description` job). */
export interface ProductExtractBody {
  response_language?: string
  effort?: ProductExtractEffort
}

/** A failed extract job's `error_code`: refused twice, past its deadline, out of room, or an answer that is not the schema. */
type ProductExtractFailure = 'refused' | 'timed_out' | 'cut' | 'unreadable'

/** One citation of a proposed value: a quote of one of the proposal's `sources` (`S1`…). */
export interface ProductProposalCitation {
  source_id: string
  quote: string
  page: number | null
  /** The quote is in that source's text as sent (whitespace and case aside); an unverified one is marked. */
  verified: boolean
}

/** One field of a proposal, as GET …/product-proposals/latest answers it. */
export interface ProductFieldProposal {
  status: 'proposed' | 'unchanged' | 'gap' | 'conflict'
  /** '' for a gap; `current_state` one of its lifecycle values. */
  value: string
  citations: ProductProposalCitation[]
  confidence: 'high' | 'medium' | 'low'
  note: string
  /** The field's value the proposal was made against, which an accept sends back. */
  seen: string
  accepted: boolean
  /** The field's value now, and whether it differs from `seen` ("Changed since the extract"). */
  current: string
  changed_since: boolean
}

/** A source an extract read: its id in the proposal (`S1`…), what was sent, and whether it was deleted since. */
export interface ProductProposalSource {
  source_id: string
  doc_id: string
  name: string
  kind: ProductSourceKind
  chars_sent: number
  cut: boolean
  deleted: boolean
}

export interface ProductProposal {
  proposal_id: string
  status: 'open' | 'partly_applied' | 'applied' | 'dismissed' | 'superseded'
  job_id: string
  created_at: string
  /** The model that answered (Sonnet 5 after a refusal) and its effort (null where the model takes none). */
  model_id: string
  effort: ProductExtractEffort | null
  sources: ProductProposalSource[]
  /** Ready sources left out by the extract's character budget. */
  skipped_sources: { doc_id: string; name: string; kind: ProductSourceKind }[]
  fields: Record<ProductContextField, ProductFieldProposal>
  /** At most 8, for the gaps and low-confidence fields. */
  questions: { field: ProductContextField; question: string }[]
}

/**
 * Who last wrote a product-context field (`field_meta.{field}`): a person (the form), an accepted extract, or the
 * assistant (its approval card, or an MCP client, agent or plan). An autonomous caller never replaces a person's value.
 */
export interface ProductFieldMeta {
  by: 'person' | 'extract' | 'assistant'
  sub: string
  at: string
  proposal_id?: string
  source_ids?: string[]
}

/** GET /projects/{id}/product-proposals/latest: the open or latest proposal, for the SPA and MCP alike. */
export interface ProductProposalLatest {
  proposal: ProductProposal | null
  context: ProductContext
  field_meta: Partial<Record<ProductContextField, ProductFieldMeta>>
  sources: ProductDoc[]
}

/** POST …/product-proposals/{proposal_id}/accept: each field with the value it was seen at, and an edited value. */
export interface AcceptProductProposalBody {
  fields: Partial<Record<ProductContextField, { seen: string; value?: string }>>
}

/**
 * The accept's answer: what was written and what was not, because the field changed since `seen` or is a person's
 * value an autonomous caller may not replace. When every field conflicts it is a 409 whose body carries `conflicts`.
 */
export interface AcceptProductProposalResult {
  applied: ProductContextField[]
  conflicts: { field: ProductContextField; reason: 'changed' | 'person_value' }[]
  status: ProductProposal['status']
}

export interface Project {
  project_id: string
  name: string
  description: string
  status: 'active' | 'archived'
  created_at: string
  updated_at: string
  persona_count: number
  document_count: number
  filters?: Record<string, unknown>
  /**
   * The backend's Kiro instructions, sent on every GET /projects/{id} response so
   * "Copy to Kiro" does not duplicate the text in the frontend bundle. Present on
   * getProject responses; absent on list responses. (The per-project
   * `kiro_export_prompt` override was retired in 3.00.00 and is not sent.)
   */
  kiro_default_export_prompt?: string
  // ── Sharing (computed by the API on every list/get/create response) ──
  // Optional so legacy fixtures and pre-permissions payloads stay valid; the
  // normalizers in projectDetailSchema.ts fill safe defaults at the boundary.
  visibility?: ProjectVisibility
  owner?: ProjectOwner | null
  access?: ProjectAccess
  member_count?: number
  /** Present on GET /projects/{id} only. */
  members?: ProjectMember[]
}

/** POST /projects request body; shared by projectsApi and the client.ts wrapper. */
export interface CreateProjectBody {
  name: string
  description?: string
  filters?: Record<string, unknown>
  /** Omitted = the server default, 'private'. */
  visibility?: ProjectVisibility
}

/** 'public' = every signed-in user can view and edit (legacy); 'private' = owner, members, admins. */
export type ProjectVisibility = 'public' | 'private'
/** A caller's effective role on one project (only read through `ProjectAccess.role`). */
type ProjectRole = 'owner' | 'admin' | 'editor' | 'viewer'
/** The roles an invited member can hold. */
export type ProjectMemberRole = 'editor' | 'viewer'

export interface ProjectOwner {
  sub: string
  username: string
  email: string
}

export interface ProjectAccess {
  role: ProjectRole | null
  can_view: boolean
  can_edit: boolean
  can_manage: boolean
}

export interface ProjectMember {
  sub: string
  role: ProjectMemberRole
  username: string
  email: string
  added_by?: string
  added_at?: string
}

/** GET /projects/{id}/members */
export interface ProjectMembersResponse {
  visibility: ProjectVisibility
  owner: ProjectOwner | null
  members: ProjectMember[]
  access: ProjectAccess
}

/** One row of GET /projects/{id}/members/candidates */
export interface ProjectMemberCandidate {
  sub: string
  username: string
  email: string
  name?: string
}

/** GET /projects/{id}/members/candidates: at most 20 rows, and whether more people match (a longer search finds them). */
export interface ProjectMemberCandidates {
  users: ProjectMemberCandidate[]
  more: boolean
}

export interface ProjectDetail {
  project: Project
  personas: ProjectPersona[]
  documents: ProjectDocument[]
  /** The per-step upstream gaps the server computed (docs/project-workspace.md → Methodology); absent from an older API. */
  methodology?: ProjectMethodology
}

/**
 * What a prioritization row IS: a project, and the concrete documents it holds.
 *
 * Returned as `rows` beside `scores` and `aggregates` on
 * `GET /projects/prioritization`, keyed by the same row id, so the page learns
 * every row's composition without a second round trip per row.
 *
 * `document_ids` are CONCRETE and stay put. "Latest of each type" is how a row is
 * first composed and not a pointer it keeps following, so generating a new PRD
 * changes no existing row — which is what keeps a ballot describing the documents
 * it was cast about. `prototype_id` is context a reviewer looks at rather than a
 * document the row is scored on, which is why it is its own field; it is `''` when
 * the project has no prototype.
 *
 * `is_frozen` says a ballot has landed, so the composition can no longer change. A
 * fact the page DISPLAYS, never one it enforces: the freeze is a condition on the
 * write itself, so a composition change racing the first ballot loses to it in the
 * database and answers 409 whatever this field said a moment earlier. The timestamp
 * behind it, and the write count the delete fences on, are deliberately NOT published
 * — a client computing the freeze itself would eventually disagree with the condition
 * that enforces it.
 */
export interface PrioritizationRow {
  row_id: string
  project_id: string
  document_ids: string[]
  prototype_id: string
  is_default: boolean
  created_at: string
  is_frozen: boolean
  /**
   * "Keep both versions": the row's `Crosses generations` label marked intentional, for
   * the document set named here (#399). `null` when nobody marked it; optional so a
   * row built by hand (tests, the ensure answer) need not state it. Whether it still
   * applies is decided by `pages/Prioritization/lineageAck.ts`.
   */
  lineage_ack?: { document_ids: string[]; acknowledged_at: string } | null
}

/**
 * What every reviewer together said about one ROW.
 *
 * A sibling of `scores` on `GET /projects/prioritization`. Where `scores` holds
 * the CALLER'S OWN ballot, this holds the cross-reviewer view: each axis is the
 * mean over the reviewers who scored that axis, and `score_spread` is the range
 * of the composite priority score — weighted exactly as `compositeScore` (api/prioritizationAxes),
 * so it is expressed in the notches the page already sorts by. Zero spread means
 * agreement, or fewer than two comparable ballots.
 *
 * Three things a consumer has to know, all decided on the backend
 * (`_aggregate_scores` in `projects_handler.py`) and repeated here because this
 * is where a frontend author reads:
 *
 *  - Rows NOBODY scored are absent, so presence means "somebody scored
 *    this" — do not treat a missing key as a zero row.
 *  - An entry can OUTLIVE its row. Ballots live beside the row record and nothing
 *    removes them in this phase, so intersect these keys with the `rows` map
 *    rather than using this one as a row index.
 *  - `score_spread` compares only reviewers who scored EVERY axis, and is 0 below
 *    two of them, so it can be 0 while `reviewer_count` is greater than 1. An
 *    absent axis counts as zero in the composite, so comparing a partially-scored
 *    ballot would report how completely people scored rather than how much they
 *    disagreed. The means describe everyone who scored; the spread describes only
 *    those comparable like for like.
 *
 * `reviewer_count` counts reviewers who scored at least one axis; a ballot
 * carrying only a note is a legal save but not a vote and is not counted.
 */
export interface PrioritizationAggregate {
  /** Active axis id → the team mean (0 = nobody scored it), as `teamRead` parsed it. */
  means: Readonly<Record<string, number>>
  reviewer_count: number
  score_spread: number
  /**
   * The team composite: the server's `composite` when it sent a readable one, else THE
   * CONTRACT formula over `means` (`compositeScore`). `null` when nothing weighted was
   * scored (a notes-only ballot).
   */
  composite: number | null
}
