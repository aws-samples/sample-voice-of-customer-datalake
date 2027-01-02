/**
 * The import dialogs' one sentence on the personal-data policy their reviews take (scrapers `importPolicyNote`,
 * 7.614.00), in English, for the source named `source` (Manual import: every JSON upload and paste).
 */
export const importPolicyNote = (source = 'Manual import'): string =>
  `Each review follows the personal-data policy of ${source}: under Redact or Summary only, the author is not kept; `
  + 'under Redact, emails, phone numbers and similar details are replaced, and Summary only keeps no text.'
