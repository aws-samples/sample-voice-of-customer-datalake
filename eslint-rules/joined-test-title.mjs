/**
 * A test's title is one string literal (7.616.00; every package's spec files since 7.617.00): the feature gate's
 * scanner (scripts/feature_gate/jsscan.py) keeps only the first of joined literals, so a title built with `+` is
 * registered by half its name. These `no-restricted-syntax` entries match the calls the scanner reads: a block (its
 * BASES) with up to three of its MODIFIERS, and an `.each(rows)` / `.skipIf(cond)` pre-call before the title's call
 * (its PRE_CALL). The scanner also follows a block bound to a name (`const later = describe.skip`), which no selector
 * can: write such a title as one literal too.
 *
 * The frontend's, the CDK's and the streaming Lambda's configs spread them into their spec block; each package's
 * suite lints a joined title through its own config (frontend/src/eslintConfig.test.ts, which also holds these names
 * to jsscan.py's; lib/eslint-joined-titles.test.ts; lambda/stream/src/eslint-joined-titles.test.ts).
 */

/** jsscan.py's BASES, MODIFIERS and PRE_CALL, copied: frontend/src/eslintConfig.test.ts fails when they drift apart. */
export const TEST_TITLE_CALLS = {
  blocks: ['describe', 'it', 'test', 'suite'],
  modifiers: ['skip', 'only', 'todo', 'fixme', 'concurrent', 'sequential', 'serial', 'parallel', 'each', 'for',
    'skipIf', 'runIf', 'fail', 'describe', 'shuffle'],
  preCalls: ['each', 'for', 'skipIf', 'runIf'],
};

/** @param {readonly string[]} names */
const namesRegex = (names) => `/^(${names.join('|')})$/`;
const TEST_BLOCK = namesRegex(TEST_TITLE_CALLS.blocks);
const TEST_MODIFIER = namesRegex(TEST_TITLE_CALLS.modifiers);
const TEST_PRE_CALL = namesRegex(TEST_TITLE_CALLS.preCalls);
const JOINED_TITLE_MESSAGE = "A test's title is one string literal: the feature gate's scanner (scripts/feature_gate/"
  + 'jsscan.py) keeps only the first of joined literals, so the test would be registered by half its name.';

/**
 * The attributes of a callee at `path` that is a block with `depth` modifiers (`it`, `it.skip`, ...).
 * @param {string} path
 * @param {number} depth
 * @returns {string}
 */
function blockChain(path, depth) {
  const block = `[${path}${'.object'.repeat(depth)}.name=${TEST_BLOCK}]`;
  const links = Array.from(
    { length: depth },
    (_, index) => `[${path}${'.object'.repeat(index)}.property.name=${TEST_MODIFIER}]`,
  );
  return [block, ...links].join('');
}

const TITLE_CALLEES = [
  ...[0, 1, 2, 3].map((depth) => blockChain('callee', depth)),
  // `it.each(rows)(title)`: the title's call is on the pre-call, whose callee ends in one of PRE_CALL.
  ...[1, 2, 3].map((depth) => `[callee.callee.property.name=${TEST_PRE_CALL}]${blockChain('callee.callee', depth)}`),
];

/** @type {{ selector: string, message: string }[]} */
export const JOINED_TEST_TITLE_SELECTORS = TITLE_CALLEES.map((callee) => ({
  selector: `CallExpression${callee} > BinaryExpression[operator="+"]:first-child`,
  message: JOINED_TITLE_MESSAGE,
}));
