/**
 * The named exports of eslint.config.js, typed for the spec that holds them to the feature gate's scanner
 * (src/eslintConfig.test.ts), so no type-check reads the config's JavaScript itself.
 */
import type { Linter } from 'eslint'

/** `no-restricted-syntax` entries refusing a test title built with `+`. */
export declare const JOINED_TEST_TITLE_SELECTORS: { selector: string; message: string }[]

/** The names those selectors match: scripts/feature_gate/jsscan.py's BASES, MODIFIERS and PRE_CALL, copied. */
export declare const TEST_TITLE_CALLS: { blocks: string[]; modifiers: string[]; preCalls: string[] }

declare const config: Linter.Config[]
export default config
