/**
 * @fileoverview The blank PR/FAQ and PRD templates in the reader's language (G188, docs/ways-of-working.md).
 *
 * A hand-written PR/FAQ or PRD (`POST /projects/{id}/documents`, `origin: human`) starts from an outline. The server
 * keeps the English one (`lambda/shared/human_documents.py` `TEMPLATES`) for a caller that sends no `content`; the
 * SPA sends this one, built from `projectDetail.json`'s `documents.blank.template`, so a person writing in Spanish
 * opens a Spanish outline. The English build is the server's template character for character
 * (`blankTemplates.test.ts`), so the two cannot drift apart unseen.
 *
 * Every key is named literally (no built key), so the locale audit sees each one in use.
 *
 * @module pages/ProjectDetail/blankTemplates
 */
import type { TFunction } from 'i18next'
import type { GatedDocType } from '../../api/aiModeApi'

/** A heading and its italic hint, as the outline writes each prompt. */
const prompt = (heading: string, hint: string): string => `${heading}\n\n_${hint}_\n\n`

/** One empty question and answer of a FAQ. */
const qa = (t: TFunction<'projectDetail'>): string =>
  `**${t('documents.blank.template.question')}** \n\n**${t('documents.blank.template.answer')}** \n`

function prfaqTemplate(t: TFunction<'projectDetail'>): string {
  return `# ${t('documents.blank.template.prfaq.pressRelease')}\n\n`
    + prompt(`## ${t('documents.blank.template.prfaq.headline')}`, t('documents.blank.template.prfaq.headlineHint'))
    + prompt(`## ${t('documents.blank.template.prfaq.subheading')}`, t('documents.blank.template.prfaq.subheadingHint'))
    + prompt(`## ${t('documents.blank.template.prfaq.summary')}`, t('documents.blank.template.prfaq.summaryHint'))
    + prompt(`## ${t('documents.blank.template.prfaq.problem')}`, t('documents.blank.template.prfaq.problemHint'))
    + prompt(`## ${t('documents.blank.template.prfaq.solution')}`, t('documents.blank.template.prfaq.solutionHint'))
    + prompt(`## ${t('documents.blank.template.prfaq.ourQuote')}`, t('documents.blank.template.prfaq.ourQuoteHint'))
    + prompt(`## ${t('documents.blank.template.prfaq.gettingStarted')}`, t('documents.blank.template.prfaq.gettingStartedHint'))
    + prompt(`## ${t('documents.blank.template.prfaq.customerQuote')}`, t('documents.blank.template.prfaq.customerQuoteHint'))
    + `# ${t('documents.blank.template.prfaq.faq')}\n\n## ${t('documents.blank.template.prfaq.externalFaq')}\n\n${qa(t)}\n`
    + `## ${t('documents.blank.template.prfaq.internalFaq')}\n\n${qa(t)}`
}

function prdTemplate(t: TFunction<'projectDetail'>): string {
  return prompt(`# ${t('documents.blank.template.prd.overview')}`, t('documents.blank.template.prd.overviewHint'))
    + prompt(`# ${t('documents.blank.template.prd.problem')}`, t('documents.blank.template.prd.problemHint'))
    + `# ${t('documents.blank.template.prd.goals')}\n\n- ${t('documents.blank.template.prd.goal')} \n`
    + `- ${t('documents.blank.template.prd.nonGoal')} \n\n`
    + prompt(`# ${t('documents.blank.template.prd.users')}`, t('documents.blank.template.prd.usersHint'))
    + `# ${t('documents.blank.template.prd.requirements')}\n\n`
    + `| # | ${t('documents.blank.template.prd.requirement')} | ${t('documents.blank.template.prd.priority')} |\n`
    + '|---|---|---|\n| 1 | | |\n\n'
    + `# ${t('documents.blank.template.prd.metrics')}\n\n- \n\n`
    + `# ${t('documents.blank.template.prd.risks')}\n\n- \n`
}

/** The blank outline of a hand-written `type`, in the language `t` speaks. */
export function blankTemplate(type: GatedDocType, t: TFunction<'projectDetail'>): string {
  return type === 'prfaq' ? prfaqTemplate(t) : prdTemplate(t)
}
