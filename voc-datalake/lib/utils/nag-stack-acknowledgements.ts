/**
 * The stack-wide cdk-nag acknowledgements of the four core stacks (bin/voc-datalake.ts applies them).
 *
 * cdk-nag 3 acknowledges each finding exactly, so every stack names the buckets and key prefixes ITS
 * roles are granted (the lists cdk-nag 2's stack-wide regexes matched in the 5.73.02 synth, both the default
 * and the all-features shape). A grant on another table or prefix is reported, not silently covered.
 *
 * VocWebSearchStack deliberately gets NONE: the gateway half has always passed cdk-nag unacknowledged (its
 * IAM is scoped to the concrete gateway ARN), and the use-case half carries its own resource-scoped
 * acknowledgements inside AnthropicUseCaseSubmission.
 */
import { WORKSPACE_PRODUCT_SOURCE_IMAGE_READ, WORKSPACE_PRODUCT_SOURCE_TEXT_READ } from '../stacks/api-job-lambdas';
import type { VocApiStack } from '../stacks/api-stack';
import type { VocCoreStack } from '../stacks/core-stack';
import type { VocIngestionStack } from '../stacks/ingestion-stack';
import type { VocProcessingStack } from '../stacks/processing-stack-consolidated';
import {
  WORKSPACE_AVATAR_OBJECTS, WORKSPACE_DESIGN_PREFIX, WORKSPACE_EXPORTS_PREFIX, WORKSPACE_LIBRARY_PREFIX,
  WORKSPACE_MEMORY_IMPORTS_PREFIX, WORKSPACE_OBJECTS_PREFIX, WORKSPACE_PRODUCT_DOCS_OBJECTS,
  WORKSPACE_PROTOTYPE_OBJECTS, WORKSPACE_RAW_FEATURE_REQUESTS_OBJECTS, WORKSPACE_RAW_LAYER_PREFIX,
  WORKSPACE_SILVER_HISTORY_PREFIX, WORKSPACE_VOICE_SCRATCH_PREFIX, QUARANTINE_PREFIX, WORKSPACE_QUARANTINE_PREFIX,
} from '../stacks/core-buckets';
import { DESIGN_ICONS_NAME, LOGO_PREVIEW_NAME } from '../stacks/design-capture';
import { WORKSPACE_RAW_EMAIL_PREFIX } from '../stacks/email-intake';
import { DEPLOYMENT_PRODUCT_DOC_READS, LIBRARY_TEXT_READS, WORKSPACE_PRODUCT_DOC_READS } from '../stacks/retention-worker';
import { acknowledgeNag } from './nag-ack';
import {
  rawDataPrefixSuppressions, s3ObjectSuppressions,
} from './nag-suppressions';

export interface CoreStacks {
  readonly core: VocCoreStack;
  readonly ingestion: VocIngestionStack;
  readonly processing: VocProcessingStack;
  readonly api: VocApiStack;
}

export function acknowledgeStackFindings({ core, ingestion, processing, api }: CoreStacks): void {
  const raw = core.rawDataBucket;
  acknowledgeNag(ingestion, [
    // raw/* and ws/{one id}/raw/*: a plugin ingestor's deployment-wide run writes raw/, a run in a workspace only that
    // workspace's bronze layer, ws/{ws}/raw/ (write-once Puts).
    // ws/{one id}/company-context/design/logo_preview_* and icons_*: voc-design-capture's puts of a workspace's
    // reference's preview and icons (company context per workspace, part 2b), as the deployment's prefixes below.
    ...s3ObjectSuppressions([
      raw.arnForObjects('raw/*'), raw.arnForObjects(`${WORKSPACE_RAW_LAYER_PREFIX}*`), ingestion.s3ImportBucket.arnForObjects('*'),
      // (8.00.00, G210) quarantine/* and ws/{one id}/quarantine/*: a redact source's message kept before its drop
      // (write-once Puts; lambda/shared/quarantine.py).
      raw.arnForObjects(`${QUARANTINE_PREFIX}*`), raw.arnForObjects(`${WORKSPACE_QUARANTINE_PREFIX}*`),
      raw.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}${LOGO_PREVIEW_NAME}*`),
      raw.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}${DESIGN_ICONS_NAME}*`),
      // (E2, 7.331.00) a workspace's email: the email inbox's write-once Put of its raw copy under ws/{one id}/raw/email_intake/
      // (email-intake.ts WORKSPACE_RAW_EMAIL_PREFIX).
      raw.arnForObjects(`${WORKSPACE_RAW_EMAIL_PREFIX}*`),
    ]),
    ...rawDataPrefixSuppressions(raw, [
      'company-context/design/logo_preview_*', 'company-context/design/icons_*', 'raw/email_intake/*',
    ]),
  ]);
  acknowledgeNag(processing, [
    // silver/*: the processor and the reprocess worker keep an item's previous version (write-once Put), and
    // voc-retention deletes those versions with the item (lambda/shared/silver_provenance.py), and (8.00.00) writes a
    // pending window's versions again, redacted, as new objects (lambda/jobs/retention/silver_redaction.py).
    // ws/{one id}/raw/* and ws/{one id}/silver/*: the processor's write-once Puts for a workspace's message
    // (docs/multi-workspace.md), and voc-retention's as for silver/*.
    // ws/{one id}/memory-imports/*: the memory extractor reads a workspace's imported page.
    ...s3ObjectSuppressions([
      raw.arnForObjects('raw/*'), raw.arnForObjects('silver/*'),
      raw.arnForObjects(`${WORKSPACE_RAW_LAYER_PREFIX}*`), raw.arnForObjects(`${WORKSPACE_SILVER_HISTORY_PREFIX}*`),
      raw.arnForObjects(`${WORKSPACE_MEMORY_IMPORTS_PREFIX}*`),
      // ws/{one id}/prototypes/*: the agent runtime's nodes and persona panel read the prototype a workspace's run judges
      // (W1, 7.617.00; GetObject only, agents/artifacts.py at the run's own scope), as prototypes/* below.
      raw.arnForObjects(WORKSPACE_PROTOTYPE_OBJECTS),
      // ws/{one id}/exports/*: a workspace's export, written by voc-workspace-export, and deleted with every version
      // by voc-retention when an erasure reaches that workspace (a derived copy, TENETS.md D5).
      raw.arnForObjects(`${WORKSPACE_EXPORTS_PREFIX}*`),
      // ws/{one id}/exports/*/work/*: the work objects an export that may not go on deletes (its own only).
      raw.arnForObjects(`${WORKSPACE_EXPORTS_PREFIX}*/work/*`),
      // ws/{one id}/*: every object of one workspace, read (GetObject only) into its export by voc-workspace-export
      // (slice 4b; lambda/shared/ws_repo.py WorkspaceObjects reads the event's workspace only, never its exports).
      raw.arnForObjects(WORKSPACE_OBJECTS_PREFIX),
      // ws/{one id}/projects/*/product_docs/raw/* and …/extracted/*: voc-retention reads a workspace's text product
      // documents for an erased address (GetObject only; lambda/jobs/retention/project_people.py, 7.43.00).
      ...WORKSPACE_PRODUCT_DOC_READS.map((key) => raw.arnForObjects(key)),
      // projects/*/product_docs/extracted/*: voc-retention reads the deployment's product documents' extracted text
      // for an erased address (GetObject only, never an upload; 7.48.00).
      ...DEPLOYMENT_PRODUCT_DOC_READS.map((key) => raw.arnForObjects(key)),
      // library/*/extracted and ws/{one id}/library/*/extracted: voc-retention reads the Documents Library's extracted
      // text for an erased address (GetObject only, never an original; 7.62.00).
      ...LIBRARY_TEXT_READS.map((key) => raw.arnForObjects(key)),
    ]),
    ...rawDataPrefixSuppressions(raw, ['memory-imports/*', 'prototypes/*', 'scratch/research_jobs/*']),
  ]);
  acknowledgeNag(api, [
    ...s3ObjectSuppressions([
      // silver/*: the feedback-edit API keeps the review as it was before an edit (write-once Put); ws/{one id}/silver/*
      // a workspace's review (docs/multi-workspace.md).
      raw.arnForObjects('*'), raw.arnForObjects('raw/*'), raw.arnForObjects('silver/*'),
      raw.arnForObjects(`${WORKSPACE_SILVER_HISTORY_PREFIX}*`),
      // ws/{one id}/raw/feedback_form/*: the feedback-form API's write-once copy of a workspace form's submission
      // (lambda/shared/feedback_form_raw.py), as raw/feedback_form/* below for a deployment form; and
      // ws/{one id}/raw/github_issues/*: the GitHub webhook's archive of a delivery to a workspace's endpoint
      // (plugins/_shared/base_webhook.py), as raw/github_issues/* below for the deployment's.
      raw.arnForObjects(`${WORKSPACE_RAW_LAYER_PREFIX}feedback_form/*`),
      raw.arnForObjects(`${WORKSPACE_RAW_LAYER_PREFIX}github_issues/*`),
      // ws/{one id}/raw/*: the manual-import API's write-once archives of an import in a workspace (7.67.00, the
      // import wizard; lambda/shared/raw_versions.py raw_root), as raw/* above for the deployment's: one workspace id
      // per pattern, its bronze layer only (api-data-lambdas.ts ManualImportLambdaRole).
      raw.arnForObjects(`${WORKSPACE_RAW_LAYER_PREFIX}*`),
      // ws/{one id}/memory-imports/*: the memory API keeps a workspace's imported page (and the extractor reads it).
      raw.arnForObjects(`${WORKSPACE_MEMORY_IMPORTS_PREFIX}*`),
      // (ws/{one id}/exports/*, signed for download by the workspaces API, is acknowledged on that grant's policy,
      // VocCoreStack's since 8.00.00: lib/stacks/api-workspace-export.ts.)
      // ws/{one id}/library/*: a workspace's Documents Library, as library/* below for the deployment's (7.62.00: the
      // projects API's presigned uploads and downloads, extracted text and deletes; lambda/shared/library_objects.py).
      raw.arnForObjects(`${WORKSPACE_LIBRARY_PREFIX}*`),
      // ws/{one id}/company-context/design/*: a workspace's design objects, read and put, as company-context/* below
      // for the deployment's (company context per workspace, part 2a: the settings API's presigned uploads, its logo
      // and its references' read copies; lambda/shared/design_assets.py design_prefix).
      raw.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}*`),
      // ws/{one id}/company-context/design/logo_preview_* and icons_*: the settings API's one delete there, a
      // reference's read copies at its archive, as company-context/design/logo_preview_* and icons_* below for the
      // deployment's (company context per workspace, part 2b).
      raw.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}${LOGO_PREVIEW_NAME}*`),
      raw.arnForObjects(`${WORKSPACE_DESIGN_PREFIX}${DESIGN_ICONS_NAME}*`),
      // ws/{one id}/projects/*/product_docs/*: a workspace's projects' product documents, as projects/*/product_docs/*
      // below for the deployment's (7.106.00, 3h-S3b: the projects API's presigned uploads, the twin's reading and
      // text, the deletes; lambda/shared/product_sources.py).
      raw.arnForObjects(WORKSPACE_PRODUCT_DOCS_OBJECTS),
      // ws/{one id}/avatars/*: a workspace's persona avatars, as avatars/* below for the deployment's (3h-S6: the
      // persona generator's and importer's new images, the projects API's regenerate, copy and sweep).
      raw.arnForObjects(WORKSPACE_AVATAR_OBJECTS),
      // ws/{one id}/prototypes/*: a workspace's prototypes, as prototypes/* below for the deployment's (3h-S7: the
      // projects API's save, Back to vN, duplicate and delete; lambda/shared/prototype_versions.py, projects.py).
      raw.arnForObjects(WORKSPACE_PROTOTYPE_OBJECTS),
      // ws/{one id}/scratch/voice/*: a workspace's voice sessions' scratch files, as scratch/voice/* below for the
      // deployment's (with the voice personas; the owner's "Fix it first", 12-13: the projects API's evidence, its
      // transcript reads and version deletes; lambda/shared/voice_sessions.py scratch_prefix).
      raw.arnForObjects(`${WORKSPACE_VOICE_SCRATCH_PREFIX}*`),
      // ws/{one id}/projects/*/product_docs/extracted/*: the document generator's read of a workspace's product
      // sources' text (3h-S8: the extract runs in its job's workspace), beside the deployment's below.
      raw.arnForObjects(WORKSPACE_PRODUCT_SOURCE_TEXT_READ),
      // ws/{one id}/projects/*/product_docs/raw/*: its read of a workspace's image upload (8.00.00: the extract sends
      // a workspace's image as the deployment's), beside the deployment's below.
      raw.arnForObjects(WORKSPACE_PRODUCT_SOURCE_IMAGE_READ),
      // ws/{one id}/raw/feature_requests/*: the engagement API's write-once Puts of a workspace's board copies, as
      // raw/feature_requests/* below for the deployment's (7.494.00).
      raw.arnForObjects(WORKSPACE_RAW_FEATURE_REQUESTS_OBJECTS),
      ingestion.s3ImportBucket.arnForObjects('*'),
      core.websiteBucket.arnForObjects('*'),
    ]),
    ...rawDataPrefixSuppressions(raw, [
      'avatars/*', 'company-context/*', 'company-context/design/logo_preview_*', 'company-context/design/icons_*',
      'library/*', 'memory-imports/*', 'projects/*/product_docs/*',
      // The document generator's read of an image upload (7.104.00), never source/, and of the deployment's sources'
      // text (a workspace's: WORKSPACE_PRODUCT_SOURCE_TEXT_READ and WORKSPACE_PRODUCT_SOURCE_IMAGE_READ, above).
      'projects/*/product_docs/raw/*', 'projects/*/product_docs/extracted/*',
      'prototypes/*', 'raw/github_issues/*', 'raw/feedback_form/*', 'raw/feature_requests/*', 'scratch/document_jobs/*',
      // With the voice personas (7.69.00): the projects API's voice sessions' scratch files.
      'scratch/voice/*',
    ]),
  ]);
}
