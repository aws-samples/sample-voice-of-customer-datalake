/**
 * Runtime normalization for GET /projects/{id}.
 *
 * Project detail is a mixed-age DynamoDB payload: sparse legacy records and
 * newer additive fields must remain readable together. Loose schemas retain
 * fields this bundle does not know yet, while known fields are made safe for
 * the components that consume them.
 */
import { VOICE_IDS } from '@stream/voice/protocol'
import { z } from 'zod'
import { deletedSourcesOrUndefined } from './deletedSources'
import { DOCUMENT_SECTIONS } from './documentSections'
import { optionalErasedEvidenceSchema } from './erasedEvidence'
import { parseEach } from './lenientFields'
import { optionalMethodologyBlock, optionalProjectMethodology } from './methodologySchema'
import { copiedFromSchema } from './personaCopiedFrom'
import { personaEvidenceMarkerSchema } from './personaEvidenceMarker'
import { UserRefSchema } from './userRefSchema'
import { asRecord } from './wireRecord'
import type {
  ProjectDocument,
} from './types'
import type {
  Project,
  ProjectAccess,
  ProjectDetail,
  ProjectMember,
  ProjectMemberCandidates,
  ProjectMembersResponse,
  ProjectPersona,
} from './projectTypes'

const optionalString = z.string().optional().catch(undefined)
const optionalNullableString = z.string().nullable().optional().catch(undefined)
const optionalNonnegativeInteger = z.number().int().nonnegative().optional().catch(undefined)
const optionalStringArray = z
  .array(z.unknown())
  .optional()
  .catch(undefined)
  .transform((items) => items?.filter((item): item is string => typeof item === 'string'))

const personaIdentitySchema = z.looseObject({
  age_range: optionalString,
  location: optionalString,
  occupation: optionalString,
  income_bracket: optionalString,
  education: optionalString,
  family_status: optionalString,
  bio: optionalString,
}).optional().catch(undefined)

const personaGoalsSchema = z.looseObject({
  primary_goal: optionalString,
  secondary_goals: optionalStringArray,
  success_definition: optionalString,
  underlying_motivations: optionalStringArray,
}).optional().catch(undefined)

const personaPainPointsSchema = z.looseObject({
  current_challenges: optionalStringArray,
  blockers: optionalStringArray,
  workarounds: optionalStringArray,
  emotional_impact: optionalString,
}).optional().catch(undefined)

const personaBehaviorsSchema = z.looseObject({
  current_solutions: optionalStringArray,
  tools_used: optionalStringArray,
  activity_frequency: optionalString,
  tech_savviness: optionalString,
  decision_style: optionalString,
}).optional().catch(undefined)

const personaContextSchema = z.looseObject({
  usage_context: optionalString,
  devices: optionalStringArray,
  time_constraints: optionalString,
  social_context: optionalString,
  influencers: optionalStringArray,
}).optional().catch(undefined)

const personaScenarioSchema = z.looseObject({
  title: optionalString,
  narrative: optionalString,
  trigger: optionalString,
  outcome: optionalString,
}).optional().catch(undefined)

const quoteSchema = z.looseObject({
  text: z.string(),
  context: optionalString,
})

const optionalQuotesSchema = z
  .array(z.unknown())
  .optional()
  .catch(undefined)
  .transform((items) => items?.flatMap((item) => {
    const parsed = quoteSchema.safeParse(item)
    return parsed.success ? [parsed.data] : []
  }))

const researchNoteSchema = z.union([
  z.string(),
  z.looseObject({
    note_id: optionalString,
    text: z.string(),
    author: optionalString,
    created_at: optionalString,
    tags: optionalStringArray,
  }),
])

const optionalResearchNotesSchema = z
  .array(z.unknown())
  .optional()
  .catch(undefined)
  .transform((items) => items?.flatMap((item) => {
    const parsed = researchNoteSchema.safeParse(item)
    return parsed.success ? [parsed.data] : []
  }))

/** A persona's id, name and tagline: the fields every persona shape (full row, library summary) carries. */
export const personaHeadlineFields = {
  persona_id: z.string().min(1),
  name: z.string().catch(''),
  tagline: z.string().catch(''),
}

const ProjectPersonaSchema = z.looseObject({
  ...personaHeadlineFields,
  created_at: z.string().catch(''),
  confidence: z.enum(['high', 'medium', 'low']).optional().catch(undefined),
  feedback_count: optionalNonnegativeInteger,
  avatar_url: optionalString,
  avatar_prompt: optionalString,
  // (7.627.00) its avatar could not be made: the detail says so and offers Regenerate
  avatar_failed: z.boolean().optional().catch(undefined),
  identity: personaIdentitySchema,
  goals_motivations: personaGoalsSchema,
  pain_points: personaPainPointsSchema,
  behaviors: personaBehaviorsSchema,
  context_environment: personaContextSchema,
  quotes: optionalQuotesSchema,
  scenario: personaScenarioSchema,
  research_notes: optionalResearchNotesSchema,
  supporting_evidence: optionalStringArray,
  source_breakdown: z.record(z.string(), z.number()).optional().catch(undefined),
  input_feedback_ids: optionalStringArray,
  copied_from: copiedFromSchema,
  /** An imported persona's input kind (`text` / `image`); absent on generated ones. */
  imported_from: optionalString,
  /** Imported or copied: the reviews behind it (api/personaEvidenceMarker.ts). */
  evidence: personaEvidenceMarkerSchema,
  evidence_feedback_ids: optionalStringArray,
  erased_evidence: optionalErasedEvidenceSchema,
  /** Kept by a replace regeneration (#429); only a literal true protects. */
  protected: z.boolean().optional().catch(undefined),
  /** Its voice when talked to (7.69.00); null = back to the default. An id the model does not have reads as absent. */
  voice_id: z.enum(VOICE_IDS).nullish().catch(undefined),
})

/** One persona row, or null when it has no usable id (company library, copy answers). */
export function normalizePersona(raw: unknown): ProjectPersona | null {
  const parsed = ProjectPersonaSchema.safeParse(raw)
  return parsed.success ? parsed.data : null
}

function withLegacyManagedDocumentType(raw: unknown): unknown {
  const record = asRecord(raw)
  if (record === null || typeof record.document_type === 'string') return raw

  const sortKey = typeof record.sk === 'string' ? record.sk : ''
  const separator = sortKey.indexOf('#')
  const legacyType = (separator === -1 ? '' : sortKey.slice(0, separator)).toLowerCase()
  if (legacyType !== 'prd' && legacyType !== 'prfaq' && legacyType !== 'prototype') return raw

  return { ...record, document_type: legacyType }
}

const ProjectDocumentSchema = z.preprocess(withLegacyManagedDocumentType, z.looseObject({
  document_id: z.string().min(1),
  document_type: z.string().trim().min(1),
  // The read's list section; one this bundle does not know is dropped, so `sectionOf` falls back to the table.
  section: z.enum(DOCUMENT_SECTIONS).optional().catch(undefined),
  title: z.string().catch(''),
  base_title: optionalString,
  version: z.number().int().positive().optional().catch(undefined),
  /** An unmanaged (research / custom) document's edit counter; absent = 1. */
  revision: z.number().int().positive().optional().catch(undefined),
  // S3-backed prototypes intentionally omit inline content. Keeping content a
  // required string after this boundary lets every consumer stay honest.
  content: z.string().catch(''),
  sk: optionalString,
  feature_idea: optionalString,
  question: optionalString,
  prototype_format: optionalString,
  prototype_url: z.url().optional().catch(undefined),
  /** A prototype's pin form (computed on read): the only form its frame's pins are forwarded to (usePinBridge). */
  pin_form_id: z.string().regex(/^pf_[0-9a-f]{16}$/).optional().catch(undefined),
  source_prd_id: optionalNullableString,
  source_prfaq_id: optionalNullableString,
  source_documents: optionalStringArray,
  merge_instructions: optionalString,
  feedback_count: optionalNonnegativeInteger,
  input_feedback_ids: optionalStringArray,
  erased_evidence: optionalErasedEvidenceSchema,
  /** A saved persona focus group's (7.64.00): its statements are synthetic, never evidence. */
  synthetic: z.boolean().optional().catch(undefined),
  revised_from_id: optionalNullableString,
  revised_from_draft_id: optionalNullableString,
  revision_feedback: optionalString,
  // A persona / document / product doc this one cited and that was later deleted: read by the
  // transform below (api/deletedSources.ts), the key omitted when there is none.
  deleted_sources: z.unknown().optional(),
  created_at: z.string().catch(''),
  updated_at: optionalString,
  // What the document skipped of the methodology, and its evidence count (api/methodologySchema.ts).
  methodology: optionalMethodologyBlock,
  origin: optionalString,
  // Who created it (a hand-written PR/FAQ / PRD, a custom document since 7.38.00): the page names them.
  created_by_sub: optionalString,
}).transform(({ deleted_sources: raw, ...doc }) => {
  const deletedSources = deletedSourcesOrUndefined(raw)
  return deletedSources === undefined ? doc : { ...doc, deleted_sources: deletedSources }
}))

// ── Sharing fields (see voc-datalake/lambda/shared/project_access.py) ──
// A legacy payload without them is a public project the caller can view; it
// is NOT assumed editable or manageable — the server stays the authority, so
// a missing field can only hide controls, never grant them.

const DEFAULT_PROJECT_ACCESS: ProjectAccess = Object.freeze({
  role: null, can_view: true, can_edit: false, can_manage: false,
})

const ProjectAccessSchema = z.object({
  role: z.enum(['owner', 'admin', 'editor', 'viewer']).nullable().catch(null),
  can_view: z.boolean().catch(true),
  can_edit: z.boolean().catch(false),
  can_manage: z.boolean().catch(false),
}).catch(() => ({ ...DEFAULT_PROJECT_ACCESS }))

const ProjectOwnerSchema = UserRefSchema.nullable().catch(null)

const ProjectMemberSchema = UserRefSchema.extend({
  role: z.enum(['editor', 'viewer']).catch('viewer'),
  added_by: optionalString,
  added_at: optionalString,
})

const MemberCandidateSchema = UserRefSchema.extend({ name: optionalString })

const VisibilitySchema = z.enum(['public', 'private']).catch('public')

const optionalMembersSchema = z
  .array(z.unknown())
  .optional()
  .catch(undefined)
  .transform((items) => (items === undefined ? undefined : parseEach(ProjectMemberSchema, items)))

const ProjectSchema = z.looseObject({
  visibility: VisibilitySchema,
  owner: ProjectOwnerSchema,
  access: ProjectAccessSchema,
  member_count: z.number().int().nonnegative().catch(0),
  members: optionalMembersSchema,
  project_id: z.string().min(1),
  name: z.string().catch(''),
  description: z.string().catch(''),
  status: z.enum(['active', 'archived']).catch('active'),
  created_at: z.string().catch(''),
  updated_at: z.string().catch(''),
  persona_count: z.number().int().nonnegative().catch(0),
  document_count: z.number().int().nonnegative().catch(0),
  filters: z.record(z.string(), z.unknown()).optional().catch(undefined),
  kiro_default_export_prompt: optionalString,
})

const ProjectDetailEnvelopeSchema = z.looseObject({
  project: ProjectSchema,
  personas: z.array(z.unknown()).catch(() => []),
  documents: z.array(z.unknown()).catch(() => []),
  // The per-step upstream gaps the Overview cards render (absent from an older API).
  methodology: optionalProjectMethodology,
})

/** One project detail response, dropping only rows with no usable identity/type. */
export function normalizeProjectDetail(raw: unknown): ProjectDetail {
  return normalizedDetail(ProjectDetailEnvelopeSchema.parse(raw))
}

function normalizedDetail(parsed: z.infer<typeof ProjectDetailEnvelopeSchema>): ProjectDetail {
  const personas: ProjectPersona[] = []
  const documents: ProjectDocument[] = []

  for (const rawPersona of parsed.personas) {
    const persona = ProjectPersonaSchema.safeParse(rawPersona)
    if (persona.success) personas.push(persona.data)
    else console.warn('[projectDetailSchema] dropping persona without a usable id')
  }

  for (const rawDocument of parsed.documents) {
    const document = ProjectDocumentSchema.safeParse(rawDocument)
    if (document.success) documents.push(document.data)
    else console.warn('[projectDetailSchema] dropping document without a usable id or type')
  }

  return { ...parsed, personas, documents }
}

const ProjectDetailBatchSchema = z.looseObject({ details: z.array(z.unknown()).catch(() => []) })

/**
 * `GET /projects?ids=…`: the details the caller can view (no personas — the batch
 * read omits them). An entry without a usable project is dropped, not fatal: one
 * damaged record must not blank the Prioritization board.
 */
export function normalizeProjectDetailBatch(raw: unknown): ProjectDetail[] {
  return ProjectDetailBatchSchema.parse(raw).details.flatMap((entry) => {
    const parsed = ProjectDetailEnvelopeSchema.safeParse(entry)
    return parsed.success ? [normalizedDetail(parsed.data)] : []
  })
}

/** One document from a write answer (an edit / restore), or null when it is unusable. */
export function normalizeProjectDocument(raw: unknown): ProjectDocument | null {
  const parsed = ProjectDocumentSchema.safeParse(raw)
  return parsed.success ? parsed.data : null
}

// ── Document versions (GET /projects/{id}/documents/{doc}/versions) ──
// A PRD / PR-FAQ version is a document row of its own (`version_id` = its
// document_id); a research / custom version is a saved revision (`r{n}`).

// What wrote a revised version (D4, `llm_metadata`): the model that answered the "Revise from
// comments" pass and its display label (null when the model has left the allowlist: the id is shown
// instead). Only what History reads; null for a version no AI wrote.
const DocumentVersionLlmSchema = z.object({
  model: z.string().min(1),
  model_label: z.string().min(1).nullable().optional().catch(null),
})

const DocumentVersionSchema = z.object({
  version_id: z.string().min(1),
  document_id: optionalString,
  version: z.number().int().positive(),
  title: z.string().catch(''),
  content: z.string().catch(''),
  created_at: z.string().nullable().catch(null),
  current: z.boolean().catch(false),
  // `revise`: a "Revise from comments" pass applied, or its proposal saved by the person (D4).
  edit_kind: z.enum(['edit', 'restore', 'revise']).nullable().optional().catch(null),
  restored_from_version: z.number().int().positive().nullable().optional().catch(null),
  llm_metadata: DocumentVersionLlmSchema.nullable().optional().catch(null),
})
export type DocumentVersion = z.output<typeof DocumentVersionSchema>

/** The versions list, newest first; an unusable row costs only itself. */
export function normalizeDocumentVersions(raw: unknown): DocumentVersion[] {
  const items = asRecord(raw)?.versions
  if (!Array.isArray(items)) return []
  return items.flatMap((item) => {
    const parsed = DocumentVersionSchema.safeParse(item)
    return parsed.success ? [parsed.data] : []
  })
}

/** Normalize GET /projects, dropping only rows without a usable project_id. */
export function normalizeProjectList(raw: unknown): { projects: Project[] } {
  const record = asRecord(raw)
  const projects = parseEach(ProjectSchema, record?.projects)
  return { ...record, projects }
}

/** Normalize one project object (e.g. the `project` of a POST /projects response). */
export function normalizeProject(raw: unknown): Project | null {
  const parsed = ProjectSchema.safeParse(raw)
  return parsed.success ? parsed.data : null
}

/** Normalize GET /projects/{id}/members. */
export function normalizeProjectMembers(raw: unknown): ProjectMembersResponse {
  const record = asRecord(raw) ?? {}
  return {
    visibility: VisibilitySchema.parse(record.visibility),
    owner: ProjectOwnerSchema.parse(record.owner),
    members: parseEach(ProjectMemberSchema, record.members),
    access: ProjectAccessSchema.parse(record.access),
  }
}

/** Normalize one member row (POST / PUT member responses); null when unusable. */
export function normalizeProjectMember(raw: unknown): ProjectMember | null {
  const parsed = ProjectMemberSchema.safeParse(raw)
  return parsed.success ? parsed.data : null
}

/** Normalize GET /projects/{id}/members/candidates (an older API sends no `more`: read as false). */
export function normalizeMemberCandidates(raw: unknown): ProjectMemberCandidates {
  const body = asRecord(raw)
  return { users: parseEach(MemberCandidateSchema, body?.users), more: body?.more === true }
}
