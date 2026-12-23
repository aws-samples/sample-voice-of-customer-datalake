/**
 * i18next-cli configuration for automatic string extraction.
 *
 * Usage: npm run i18n:extract (npx i18next-cli extract)
 *
 * Scans src/ for t() calls and updates public/locales/{lang}/{ns}.json files.
 * New keys get the key itself as their English value and an empty value in
 * every other locale. It REWRITES the locale files: an authoring tool, not a
 * gate (the read-only gate is scripts/i18n-check.mjs).
 *
 * @type {import('i18next-cli').I18nextToolkitConfig}
 */
export default {
  locales: ['en', 'es', 'fr', 'de', 'ko', 'pt', 'ja', 'zh', 'pl'],
  extract: {
    input: ['src/**/*.{ts,tsx}'],
    output: 'public/locales/{{language}}/{{namespace}}.json',
    primaryLanguage: 'en',
    defaultNS: 'common',
    nsSeparator: ':',
    keySeparator: '.',
    sort: true,
    indentation: 2,
    // Keep existing translations — many keys are referenced dynamically
    // (e.g. t(item.labelKey)) and can't be statically detected by the extractor.
    removeUnusedKeys: false,
    // Code comments name example keys (`'common:breadcrumbs.x'`); the previous extractor never read them.
    extractFromComments: false,
    // English gets the key (or the default the code passes) as its value,
    // every other locale an empty string to translate.
    defaultValue: (key, _namespace, language, value) => (language === 'en' ? value || key : ''),
  },
}
