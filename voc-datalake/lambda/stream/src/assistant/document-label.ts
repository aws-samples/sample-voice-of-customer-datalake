/**
 * How a project document is named to a person and to the model: the persona round's labels, the
 * consulted documents and the SPA's `#` mention menu (frontend/src/assistant/mentions/mentionModel.ts
 * imports this module through `@stream`), so a picked document reads the same everywhere.
 * Pure on purpose: no imports, because the SPA bundles it.
 */

/** The fields a label reads; a stored document may lack either. */
interface LabelledDocument {
  readonly title?: string;
  readonly version?: number;
}

/** "Title (v2)": the stored title, with the version added when the title does not carry it yet. */
export function documentLabel(document: LabelledDocument): string {
  const title = (document.title ?? '').trim() || 'Untitled';
  if (document.version === undefined) return title;
  const suffix = `(v${String(document.version)})`;
  return title.endsWith(suffix) ? title : `${title} ${suffix}`;
}
