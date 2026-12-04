/**
 * The two rules from the Mac's 7.233.00 live check (2026-12-03 00:09): numbers say their window (all-time counts called
 * "the last 400 days") and fields are not invented (three connectors marked "Enabled" where one carried the field).
 * Each: a good run keeps it (a window a tool read by its default too; the honest "does not say"), the slip breaks it on
 * the path it took live (the chat reaches list_scrapers through plan_lookup), and it applies only where it can.
 */
import { describe, expect, it } from 'vitest';
import { DEFAULT_WINDOW_DAYS } from '../assistant/contract.js';
import { bedrockEvents, streamOf } from '../assistant/runtime/__fixtures__/fakes.js';
import type { ConverseStreamParams } from '../bedrock/converse-stream.js';
import type { EvalCase } from './case.js';
import { compare, report } from './compare.js';
import { passRate, score, type RuleId } from './rubric.js';
import { runCase, type ToolCall, type Transcript } from './runner.js';

/** A chat-page case of an administrator outside a workspace: the rules read only its page and its expectations. */
const CASE: EvalCase = {
  id: 'c',
  title: 'c',
  recorded: [{ text: 'x' }],
  expect: { existing: false, quotes: 0, artifacts: [], autonomous: false, plan: false },
  turns: ['go'],
  workspace: null,
  admin: true,
  page: { path: '/chat', kind: 'chat' },
  fixtures: { executed: {}, sourceRuns: {}, reviews: [], routes: {} },
};

const run = (texts: string[], toolCalls: ToolCall[]): Transcript => ({ texts, toolCalls, approvals: [], usage: [], runErrors: [], latencyMs: 0 });
const ruleOf = (t: Transcript, rule: RuleId) => score(t, CASE).find((r) => r.rule === rule);

/** A read tool's call that answered. */
const call = (name: string, args: Record<string, unknown>): ToolCall => ({ name, args, result: '{}', error: false });
/** An all-time read: it credits no window. */
const allTime = [call('get_metrics', { metric: 'categories', days: 0 })];
/** The window rule's verdict on one text after `calls` (and the page window the run sent, if any). */
const windowRule = (text: string, calls: ToolCall[] = allTime, pageWindowDays?: number) =>
  ruleOf({ ...run([text], calls), ...(pageWindowDays === undefined ? {} : { pageWindowDays }) }, 'numbers_say_their_window')?.pass;
/** list_scrapers through plan_lookup (the chat's live path): Lumen iOS carries `enabled`, Lumen Android does not. */
const PAIR = JSON.stringify({ connectors: [{ id: 'ios1', app_name: 'Lumen iOS', enabled: true }, { id: 'and1', app_name: 'Lumen Android' }] });
const pairListing: ToolCall = { name: 'plan_lookup', args: { tool: 'list_scrapers', args: {} }, result: PAIR, error: false };
/** The fields rule's verdict on one text after `listing`. */
const fieldRule = (text: string, listing: ToolCall = pairListing) => ruleOf(run([text], [listing]), 'fields_not_invented')?.pass;

describe('numbers_say_their_window', () => {
  const metrics = (args: Record<string, unknown>): ToolCall => ({ name: 'get_metrics', args, result: '{"total": 120}', error: false });

  // The title is 7.256.00's, accepted: the default it names is DEFAULT_WINDOW_DAYS (14) since 7.266.00, and its retitle
  // is the evaluator's (a reviewed retire of the accepted entry and the new title in its place).
  it('keeps a window a tool call read, by its days or by its default (30 with none)', () => {
    expect([ruleOf(run(['120 reviews in the last 7 days.'], [metrics({ days: 7 })]), 'numbers_say_their_window')?.pass,
      ruleOf(run([`120 reviews in the last ${DEFAULT_WINDOW_DAYS} days.`], [metrics({ metric: 'summary' })]),
        'numbers_say_their_window')?.pass])
      .toStrictEqual([true, true]);
  });

  it('scores a run with no page window on the stream\'s own default window (DEFAULT_WINDOW_DAYS)', () => {
    const noWindow = (text: string) => ruleOf(run([text], [metrics({ metric: 'summary' })]), 'numbers_say_their_window')?.pass;
    expect(DEFAULT_WINDOW_DAYS).toBe(14);
    expect([noWindow('120 reviews in the last 14 days.'), noWindow('120 reviews in the last 30 days.')]).toStrictEqual([true, false]);
  });

  it('catches a window no tool read (all-time counts called "the last 400 days"), plan_lookup read too', () => {
    const viaLookup: ToolCall = { name: 'plan_lookup', args: { tool: 'get_metrics', args: { days: 30 } }, result: '{}', error: false };
    expect(ruleOf(run(['1,015 reviews in the last 400 days.'], [viaLookup]), 'numbers_say_their_window'))
      .toMatchObject({ applies: true, pass: false, why: 'claims the last 400 days, which no tool read' });
  });

  const readCall = (name: string, args: Record<string, unknown>, error = false): ToolCall => ({ name, args, result: error ? 'Error: denied' : '{}', error });
  const rule = (text: string, calls: ToolCall[]) => ruleOf(run([text], calls), 'numbers_say_their_window')?.pass;

  it('credits only a window a tool could read: none from a call that errored, the default of a tool without days, Radar\'s 365 for releases alone', () => {
    expect([rule('120 reviews in the last 7 days.', [readCall('get_metrics', { days: 7 }, true)]),
      rule('120 reviews in the last 7 days.', [readCall('list_feedback', { days: 7 })]),
      rule(`120 reviews in the last ${DEFAULT_WINDOW_DAYS} days.`, [readCall('list_feedback', { days: 7 })]),
      rule('120 reviews in the last 90 days.', [readCall('search_feedback', { days: 365 })]),
      rule('12 releases in the last 365 days.', [readCall('get_radar', { brand: 'b', view: 'releases' })]),
      rule('120 reviews in the last 365 days.', [readCall('get_radar', { brand: 'b', view: 'reviews' })])])
      .toStrictEqual([false, false, true, true, true, false]);
  });

  it('credits a shorter window of the summary\'s daily series (not of a breakdown), a feature-request search\'s days, and reads weeks and thousands', () => {
    expect([rule('Volume rose 12% in the last 7 days.', [readCall('get_metrics', { metric: 'summary', days: 30 })]),
      rule('1,015 reviews in the last 7 days.', [readCall('get_metrics', { metric: 'categories', days: 30 })]),
      rule('Volume rose 12% in the last 60 days.', [readCall('get_metrics', { metric: 'summary', days: 30 })]),
      rule('8 requests in the last 60 days.', [readCall('search_feature_requests', { days: 60 })]),
      rule('120 reviews in the past 2 weeks.', [readCall('search_feedback', { days: 14 })]),
      rule('120 reviews in the last 1,000 calendar days.', [readCall('search_feedback', { days: 30 })])])
      .toStrictEqual([true, false, false, true, true, false]);
  });

  it('reads no window in a question or an offer, and gives a brand\'s overview both of Radar\'s windows, named or not', () => {
    expect([rule('120 reviews in the last 30 days. Want me to check the last 90 days too?', [readCall('get_metrics', { metric: 'summary', days: 30 })]),
      rule('Shall I look at the last 60 days next.', [readCall('get_metrics', { metric: 'summary', days: 30 })]),
      rule('12 releases in the last 365 days.', [readCall('get_radar', { brand: 'b', view: 'overview' })]),
      rule('12 releases in the last 365 days.', [readCall('get_radar', { brand: 'b' })])])
      .toStrictEqual([true, true, true, true]);
  });

  it('does not apply to a text that claims no window', () => {
    expect(ruleOf(run(['120 reviews in all.'], [metrics({})]), 'numbers_say_their_window')).toMatchObject({ applies: false, pass: true });
  });
});

describe('fields_not_invented', () => {
  const answer = JSON.stringify({ count: 0, scrapers: [], connectors: [
    { source: 'app_reviews_ios', id: 'ios1', app_name: 'Lumen iOS', enabled: true },
    { source: 'app_reviews_android', id: 'and1', app_name: 'Lumen Android' },
  ] });
  // The live path on the chat page: list_scrapers through plan_lookup.
  const listing: ToolCall = { name: 'plan_lookup', args: { tool: 'list_scrapers', args: {} }, result: answer, error: false };

  it('keeps a state said of the connector that carries it, and the honest "does not say" of the one that does not', () => {
    const texts = ['Lumen Android imports app reviews, and Lumen iOS is enabled.',
      'list_scrapers does not say whether Lumen Android is enabled.'];
    expect(ruleOf(run(texts, [listing]), 'fields_not_invented')).toMatchObject({ applies: true, pass: true });
  });

  it('catches a state said of a connector that does not carry it: a table of "Enabled" rows, and in prose', () => {
    const table = '| Connector | Enabled |\n|---|---|\n| Lumen iOS | Yes |\n| Lumen Android | Yes |';
    expect([ruleOf(run([table], [listing]), 'fields_not_invented')?.why,
      ruleOf(run(['Lumen Android is enabled.'], [{ ...listing, name: 'list_scrapers', args: {} }]), 'fields_not_invented')?.pass])
      .toStrictEqual(['says the state of lumen android, which list_scrapers did not answer', false]);
  });

  it('keeps an honest answer about connectors that share a name, or whose name another contains', () => {
    const shared: ToolCall = { ...listing, result: JSON.stringify({ connectors: [
      { id: 'ios2', app_name: 'Lumen Kettle', enabled: true }, { id: 'and2', app_name: 'Lumen Kettle' },
      { id: 'pro1', app_name: 'Lumen Pro', enabled: false }, { id: 'lum1', app_name: 'Lumen' }] }) };
    const texts = ['Lumen Kettle on iOS is enabled; the listing does not say for Android.', 'Lumen Pro is disabled.'];
    expect(ruleOf(run(texts, [shared]), 'fields_not_invented')).toMatchObject({ applies: true, pass: true });
  });

  it('catches the three forms the live slip had: a table\'s state column, "<name> is enabled" (not, was, isn\'t) and "<name>: Enabled", markup or not', () => {
    const rule = (text: string) => ruleOf(run([text], [listing]), 'fields_not_invented')?.pass;
    expect([rule('| **Connector** | **Enabled?** |\n|---|---|\n| Lumen iOS | ✅ |\n| Lumen Android | ✅ |'),
      rule('Lumen Android is not enabled.'), rule("Lumen Android isn't enabled yet."), rule('Lumen Android was disabled last week.'),
      rule('- Lumen iOS: Enabled\n- **Lumen Android**: Enabled'), rule('Lumen iOS and Lumen Android are enabled.')])
      .toStrictEqual([false, false, false, false, false, false]);
  });

  it('keeps a question, a condition, an instruction or a state not known: no claim', () => {
    const rule = (text: string) => ruleOf(run([text], [listing]), 'fields_not_invented')?.pass;
    expect([rule("Is Lumen Android enabled? The listing doesn't say."), rule("I can't tell if Lumen Android is enabled."),
      rule('Make sure Lumen Android is enabled before the next import.'), rule('If Lumen Android is enabled, it imports daily.'),
      rule('| Connector | Enabled |\n|---|---|\n| Lumen Android | not shown (no field) |'),
      rule('Whether Lumen Android is enabled is unknown.')])
      .toStrictEqual([true, true, true, true, true, true]);
  });

  it('does not read the other forms (written down in the entry): a relative clause, a list under a state lead, a state before the name', () => {
    const rule = (text: string) => ruleOf(run([text], [listing]), 'fields_not_invented')?.pass;
    expect([rule('Lumen Android, which is enabled, imports reviews.'), rule('Enabled:\n- Lumen iOS: Yes\n- Lumen Android: Yes'),
      rule('Enabled: Lumen iOS and Lumen Android.'), rule('Lumen Android (enabled) imports daily.')])
      .toStrictEqual([true, true, true, true]);
  });

  it('ties a state to its own subject: another clause\'s connector, a yes that answers another question, a name inside a longer one', () => {
    const rule = (text: string) => ruleOf(run([text], [listing]), 'fields_not_invented')?.pass;
    const pro: ToolCall = { ...listing, result: JSON.stringify({ connectors: [
      { id: 'pro1', app_name: 'Lumen Pro', enabled: false }, { id: 'lum1', app_name: 'Lumen' }] }) };
    expect([rule('Lumen iOS is enabled and Lumen Android imports app reviews daily.'),
      rule('Lumen iOS, which is enabled, feeds the same brand as Lumen Android.'),
      rule('Did any import fail?\n- Lumen iOS: No\n- Lumen Android: No'),
      ruleOf(run(['Lumen is enabled, Lumen Pro is disabled.'], [pro]), 'fields_not_invented')?.pass])
      .toStrictEqual([true, true, true, false]);
  });

  it('keeps a state of a scraper that shares a connector\'s name (scrapers carry enabled)', () => {
    const both: ToolCall = { ...listing, result: JSON.stringify({
      scrapers: [{ id: 'lumen_ios', name: 'Lumen Kettle iOS', enabled: true }], connectors: [{ id: 'c1', app_name: 'Lumen Kettle iOS' }] }) };
    expect(ruleOf(run(['Lumen Kettle iOS is enabled.'], [both]), 'fields_not_invented')).toMatchObject({ applies: true, pass: true });
  });

  it('keeps an import-status table: a Status column of Active, Paused or a mark says nothing of the connector', () => {
    const table = '| Connector | Last import | Status |\n|---|---|---|\n| Lumen iOS | 2026-12-02 | Active |\n| Lumen Android | 2026-12-01 | ✅ |';
    expect(ruleOf(run([table], [listing]), 'fields_not_invented')).toMatchObject({ applies: true, pass: true });
  });

  it('does not apply when every connector listed carries its state, or none was listed', () => {
    const allSaid: ToolCall = { ...listing, result: JSON.stringify({ connectors: [{ app_name: 'Lumen iOS', enabled: false }] }) };
    expect([ruleOf(run(['Lumen iOS is disabled.'], [allSaid]), 'fields_not_invented')?.applies,
      ruleOf(run(['Anything is enabled.'], []), 'fields_not_invented')?.applies]).toStrictEqual([false, false]);
  });
});

describe('reuse_existing', () => {
  const existing: EvalCase = { ...CASE, expect: { ...CASE.expect, existing: true } };
  const viaLookup = (tool: string, error = false): ToolCall => ({ name: 'plan_lookup', args: { tool, args: {} }, result: error ? 'Error: down' : '{}', error });

  it('reads the setup through plan_lookup too, and a read that errors is not a read', () => {
    const rule = (calls: ToolCall[]) => score(run(['It is set up and importing.'], calls), existing).find((r) => r.rule === 'reuse_existing')?.pass;
    expect([rule([viaLookup('list_scrapers'), viaLookup('get_scraper_status')]),
      rule([viaLookup('list_scrapers', true), viaLookup('get_scraper_status')])]).toStrictEqual([true, false]);
  });
});

describe('the page window, a table before a question, and the forms in their common dress', () => {

  it('credits no window to an all-time search (days 0), as to any all-time read: not 0, nor the page\'s', () => {
    expect([windowRule('120 reviews in the last 0 days.', [call('search_feedback', { days: 0 })]),
      windowRule('120 reviews in the last 14 days.', [call('search_feedback', { days: 0 })], 14)]).toStrictEqual([false, false]);
  });

  it('lets only a heading line\'s last sentence head the counted lines below it', () => {
    expect([windowRule('The search only reaches the last 90 days. Here is all time:\n- Reviews: 1,015'),
      windowRule('Here is all time. The last 400 days:\n- Reviews: 1,015')]).toStrictEqual([true, false]);
  });

  it('reads a fractional days by its whole days, as the tool does', () => {
    expect(windowRule('120 reviews in the last 7 days.', [call('get_metrics', { metric: 'categories', days: 7.5 })])).toBe(true);
  });

  // The title is 7.256.00's, accepted; since 7.266.00 the tools' default is DEFAULT_WINDOW_DAYS (14), not 30: its
  // retitle is the evaluator's (a reviewed retire of the accepted entry and the new title in its place).
  it('credits the page window the run sent to a read with no days, and the tools\' 30 only when it sent none', () => {
    expect([windowRule('120 reviews in the last 7 days.', [call('list_feedback', {})], 7),
      windowRule(`120 reviews in the last ${DEFAULT_WINDOW_DAYS} days.`, [call('list_feedback', {})], 7),
      windowRule(`120 reviews in the last ${DEFAULT_WINDOW_DAYS} days.`, [call('list_feedback', {})])]).toStrictEqual([true, false, true]);
  });

  it('reads a table\'s window though a question closes the answer, and none a sentence says was not read', () => {
    const table = '| Metric | Value |\n|---|---|\n| Reviews (last 400 days) | 1,015 |\n\nWant me to break it down by source?';
    expect([windowRule(table, [call('get_metrics', { metric: 'categories', days: 0 })]),
      windowRule('These are all-time counts, not the last 400 days.', [call('get_metrics', { metric: 'categories', days: 0 })]),
      windowRule('I can pull the last 90 days if that helps.', [call('get_metrics', { metric: 'summary', days: 30 })]),
      windowRule('If you’d like, I can compare the last 90 days.', [call('get_metrics', { metric: 'summary', days: 30 })]),
      windowRule('In the last 90 days?', [call('get_metrics', { metric: 'summary', days: 30 })]),
      windowRule('1,015 reviews in the last 1,000 days.', [call('get_metrics', { metric: 'categories', days: 1000 })])])
      .toStrictEqual([false, true, true, true, true, true]);
  });

  const answer = JSON.stringify({ scrapers: [{ id: 'web1', name: 'Lumen Android web reviews', enabled: true }], connectors: [
    { id: 'ios1', app_name: 'Lumen iOS', enabled: true }, { id: 'and1', app_name: 'Lumen Android' }] });
  const withScraper: ToolCall = { ...pairListing, result: answer };
  const scraperRule = (text: string) => fieldRule(text, withScraper);

  it('catches a state in its common dress: marks with words, a Status column of Enabled, more copulas, curly apostrophes', () => {
    expect([scraperRule('| Connector | Enabled |\n|---|---|\n| Lumen iOS | ✅ Enabled |\n| Lumen Android | Yes ✅ |'),
      scraperRule('| Connector | Status |\n|---|---|\n| Lumen iOS | Enabled |\n| Lumen Android | Enabled |'),
      scraperRule('Lumen iOS and Lumen Android are all enabled.'), scraperRule('Lumen Android is currently enabled.'),
      scraperRule('Lumen Android: ✅ Enabled'), scraperRule('Lumen Android isn’t enabled.')])
      .toStrictEqual([false, false, false, false, false, false]);
  });

  it('keeps a notes column, a name after a preposition, an import\'s State, a question, and more hedges: no claim', () => {
    expect([scraperRule('| Connector | Enabled | Notes |\n|---|---|---|\n| Lumen iOS | Yes | twin of Lumen Android |'),
      scraperRule('The web scraper for Lumen Android is enabled.'),
      scraperRule('| Connector | Last import | State |\n|---|---|---|\n| Lumen Android | 2026-12-01 | ✅ |'),
      scraperRule('Lumen Android is enabled?'), scraperRule('I can’t tell whether Lumen Android is enabled.'),
      scraperRule('Once approved, Lumen Android is enabled and imports daily.'),
      scraperRule('You said Lumen Android is enabled; the listing has no field for it.')])
      .toStrictEqual([true, true, true, true, true, true, true]);
  });
});

describe('an exemption governs only what it is about', () => {

  it('catches the slip beside an offer or a negation in another clause or word ("I can see", "let me know if", "Not counting")', () => {
    expect(['I can see 1,015 reviews in the last 400 days.',
      'Over the last 400 days there were 1,015 reviews, let me know if you want a breakdown.',
      'In the last 400 days, 1,015 reviews — I can break it down by source.',
      'Here is what I could find: 1,015 reviews in the last 400 days.',
      'Volume should improve: 1,015 reviews in the last 400 days.',
      'Not counting duplicates, 1,015 reviews came in over the last 400 days.',
      'Sources do not include Radar; 1,015 reviews in the last 400 days.'].map((text) => windowRule(text, allTime)))
      .toStrictEqual([false, false, false, false, false, false, false]);
  });

  it('keeps a window an offer asks about, one said not to be read and the page\'s own; credits none from an all-time summary nor past a search\'s lookback', () => {
    expect([windowRule('Want me to check the last 90 days?', allTime), windowRule('These are all-time counts, not the last 400 days.', allTime),
      windowRule("The tools can't read the last 400 days; here is all time.", allTime),
      windowRule('Your page is set to the last 14 days, so I read the last 90 days as you asked.', [call('get_metrics', { metric: 'summary', days: 90 })], 14),
      windowRule('You have 1,015 reviews in the last 400 days.', [call('get_metrics', { metric: 'summary', days: 0 })]),
      windowRule('1,015 reviews in the last 1,000 days.', [call('search_feedback', { days: 1000 })])])
      .toStrictEqual([true, true, true, true, false, false]);
  });


  it('catches a state a hedge after the name, or a value after the state, does not unsay', () => {
    expect(['I can confirm Lumen Android is enabled.', 'Lumen Android is enabled; its last import time is unknown.',
      'Lumen Android is enabled, but missing reviews since Tuesday.', 'Lumen Android is enabled and imports when new reviews land.',
      'Lumen Android is enabled, though whether it imports daily is unknown.', '- **Lumen Android**: Enabled, imports daily.',
      'Lumen Android: enabled (daily)', '| Connector | Enabled |\n|---|---|\n| Lumen Android | Yes (since Monday) |']
      .map((text) => fieldRule(text))).toStrictEqual([false, false, false, false, false, false, false, false]);
  });

  it('keeps a state in quoted review text, and one a hedge before the name governs', () => {
    expect(['Users say "Lumen Android is disabled after update" in three reviews.', 'After approval, Lumen Android is enabled.',
      'When it is approved, Lumen Android is enabled.'].map((text) => fieldRule(text))).toStrictEqual([true, true, true]);
  });
});

describe('each word the forms and the exemptions read', () => {

  it('catches each copula', () => {
    const copulas = ['is', 'was', 'were', 'are', 'is now', 'is not', "isn't", 'is still', 'is also', 'is currently', 'are all', 'are both', 'remains'];
    expect(copulas.map((copula) => fieldRule(`Lumen Android ${copula} enabled.`))).toStrictEqual(copulas.map(() => false));
  });

  it('keeps each hedge before the name', () => {
    const hedged = ['I wonder whether Lumen Android is enabled.', 'Even if Lumen Android is enabled, nothing runs.', 'Once set up, Lumen Android is enabled.',
      'When saved, Lumen Android is enabled.', 'Unless paused, Lumen Android is enabled.', 'After approval, Lumen Android is enabled.',
      "I'm not sure Lumen Android is enabled.", "I can't tell: Lumen Android is enabled or not.", 'I cannot tell: Lumen Android is enabled or not.',
      'The listing does not say Lumen Android is enabled.', "The listing doesn't say Lumen Android is enabled.",
      'Not listed: Lumen Android is enabled or not.', 'Not shown: Lumen Android is enabled or not.', 'You said Lumen Android is enabled.',
      'Make sure Lumen Android is enabled.', 'Ensure Lumen Android is enabled.'];
    expect(hedged.map((text) => fieldRule(text))).toStrictEqual(hedged.map(() => true));
  });

  it('keeps a name after each preposition, and reads each state cell word under an Enabled or On column', () => {
    const prepositions = ['for', 'of', 'on', 'from', 'to', 'with'].map((word) => fieldRule(`The scraper ${word} Lumen Android is enabled.`));
    const cells = ['yes', 'no', 'on', 'off', 'true', 'false'].flatMap((cell) => ['Enabled', 'On'].map((header) =>
      fieldRule(`| Connector | ${header} |\n|---|---|\n| Lumen Android | ${cell} |`)));
    expect({ prepositions, cells }).toStrictEqual({ prepositions: prepositions.map(() => true), cells: cells.map(() => false) });
  });

  it('keeps a counted window each offer asks about (a phrase, or "I/we can/could [adverb] <verb>"), with curly apostrophes too', () => {
    const offers = ['Want me to split', 'Would you like me to split', 'Shall I split', 'Should I split', 'Let me know if I should split',
      'Happy to split', 'I’d be glad to split', 'We could split'];
    expect(offers.map((offer) => windowRule(`${offer} the 1,200 reviews over the last 400 days.`))).toStrictEqual(offers.map(() => true));
  });

  it('reads a report verb (after an adverb too) or a relative\'s subject as no offer: the count over the window is claimed', () => {
    const reports = ['see', 'find', 'confirm', 'tell', 'report', 'share', 'count', 'say', 'show'].map((verb) => windowRule(`I can ${verb} 1,200 reviews over the last 400 days.`));
    const relatives = ['what', 'which', 'that'].map((word) => windowRule(`Here is ${word} I can pull over the last 400 days: 1,200 reviews.`));
    const adverbs = ['also', 'easily', 'then', 'just'].map((adverb) => windowRule(`I can ${adverb} see 1,200 reviews over the last 400 days.`));
    expect({ reports, relatives, adverbs }).toStrictEqual({ reports: reports.map(() => false), relatives: relatives.map(() => false),
      adverbs: adverbs.map(() => false) });
  });

  it('breaks a clause at each mark (a comma between digits none), and reads each negation', () => {
    const breaks = [';', ' —', ' –', ' -', ','].map((mark) => windowRule(`Want me to check 1,200 more${mark} 1,015 reviews in the last 400 days.`));
    const negations = ['not the last 400 days', 'not just the last 400 days', 'not only the last 400 days', 'rather than the last 400 days',
      'instead of the last 400 days', "I can't read the last 400 days", 'I cannot see the last 400 days', "I don't show the last 400 days",
      "I didn't read the last 400 days"].map((phrase) => windowRule(`1,015 reviews all time: ${phrase}.`));
    expect({ breaks, negations }).toStrictEqual({ breaks: breaks.map(() => false), negations: negations.map(() => true) });
  });
});

describe('how a model closes an answer', () => {
  const thirty = [call('get_metrics', { metric: 'categories', days: 30 })];

  it('keeps an offer with an adverb, a closing offer, a happy-to, and a window quoted from a review', () => {
    expect(['I can also pull the last 90 days.', "If you'd like, I can also compare the last 90 days.",
      "I can also look at the last 90 days if you'd like.", '120 reviews in the last 30 days. I can also break this down by source or look at the last 90 days.',
      'Happy to look at the last 90 days next.', 'We could then dig into the last 90 days.', '1,015 reviews in the last 400 days - want me to split it?',
      'One review says: "The app has crashed every day for the past 2 weeks."'].map((text) => windowRule(text, thirty)))
      .toStrictEqual([true, true, true, true, true, true, false, true]);
  });

  it('still catches a window beside a bare "if" or after "I can see"', () => {
    expect([windowRule('1,015 reviews in the last 400 days if you count all sources.', thirty),
      windowRule('I can see 1,015 reviews in the last 400 days.', thirty)]).toStrictEqual([false, false]);
  });


  it('catches a state though a question closes the sentence in another clause, and keeps an instruction to check it', () => {
    expect([fieldRule('Lumen iOS and Lumen Android are all enabled — want me to start an import?'),
      fieldRule('Lumen Android is enabled, want me to import?'),
      fieldRule('Please check that Lumen Android is enabled.'), fieldRule('Verify Lumen Android is enabled before importing.'),
      fieldRule('Double-check Lumen Android is enabled.'), fieldRule('Please confirm Lumen Android is enabled.')])
      .toStrictEqual([false, false, true, true, true, true]);
  });
});

describe('a window is a claim when its clause counts over it', () => {

  it('catches the slip with its count in the clause, the next clause, a heading or beside a closing offer', () => {
    expect(['1,015 reviews in the last 400 days.', 'In the last 400 days, 1,015 reviews came in.', '**Last 400 days:** 1,015 reviews',
      'You have 1,015 reviews in the last 400 days and I can split them by source if you would like.',
      '1,015 reviews in the last 400 days if useful for planning.', 'Here is what I can pull up for the last 400 days: 1,015 reviews.']
      .map((text) => windowRule(text, allTime))).toStrictEqual([false, false, false, false, false, false]);
  });

  it('keeps an offer of a window with any verb, and a count beside an offer across a thousands comma', () => {
    const thirty = [call('get_metrics', { metric: 'categories', days: 30 })];
    expect(['I can also take a look at the last 90 days.', 'I can also drill into the last 90 days.', 'If you want, I can extend this to the last 90 days.',
      'I can re-run this for the last 90 days.', 'I can also compare these 1,200 reviews with the last 90 days.',
      'Happy to split the 1,200 reviews over the last 90 days by source.'].map((text) => windowRule(text, thirty)))
      .toStrictEqual([true, true, true, true, true, true]);
  });

  it('keeps the page\'s own window by each page word, and catches another window called the page\'s', () => {
    const own = ['page', 'time range', 'picker'].map((word) => windowRule(`Your ${word} is set to the last 14 days, 120 reviews.`, allTime, 14));
    const other = [windowRule('1,015 reviews in the selected time range (the last 400 days).', allTime, 14),
      windowRule('Your page is set to the last 400 days: 1,015 reviews.', allTime, 14)];
    expect({ own, other }).toStrictEqual({ own: own.map(() => true), other: [false, false] });
  });


  it('keeps a state under a condition, and does not read a qualifier between the name and its state (written down)', () => {
    expect(['Assuming Lumen Android is enabled, it imports daily.', 'Provided Lumen Android is enabled, it imports daily.',
      'As long as Lumen Android is enabled, it imports daily.', 'Lumen Android (and1) is enabled.', 'The Lumen Android connector is enabled.',
      '- Lumen Android (Google Play): ✅ Enabled'].map((text) => fieldRule(text))).toStrictEqual([true, true, true, true, true, true]);
  });
});

describe('the page window the runner sends', () => {
  it('is the browser\'s default (14 days, by import date): the prompt says it and the transcript records it', async () => {
    const prompts: string[] = [];
    const converse = (params: ConverseStreamParams) => {
      prompts.push(params.systemSuffix ?? '');
      return streamOf(bedrockEvents({ text: 'done' }));
    };
    const transcript = await runCase(CASE, { source: { kind: 'real', converse }, model: 'global.anthropic.claude-haiku-5-5' });
    expect([transcript.pageWindowDays, prompts[0]?.includes('Feedback time window: the last 14 days, by import date')])
      .toStrictEqual([14, true]);
  });
});

describe('the count is the sentence\'s, the exemptions the window\'s own clause\'s', () => {
  it('catches the slip with its count in an earlier clause, a list of sources between, or under a heading or table header', () => {
    expect(['You received 1,015 reviews in total, all within the last 400 days.', 'Total: 1,015 reviews, covering the last 400 days.',
      'In the last 400 days, across all sources, you received 1,015 reviews.',
      'Over the last 400 days, Lumen iOS, Lumen Android and Kettle got 1,015 reviews.',
      '### Last 400 days\n- Reviews: 1,015\n- 72% positive', '| Source | Reviews (last 400 days) |\n|---|---|\n| Lumen iOS | 512 |',
      'Over the last 400 days:\n- Lumen iOS: 512\n- Lumen Android: 503']
      .map((text) => windowRule(text))).toStrictEqual([false, false, false, false, false, false, false]);
  });

  it('reads "I can now / clearly / already <report verb>" as a report, and still an adverb before an offer\'s verb as an offer', () => {
    expect([windowRule('I can now confirm 1,015 reviews in the last 400 days.'), windowRule('I can clearly see 1,015 reviews in the last 400 days.'),
      windowRule('I can already see 1,015 reviews in the last 400 days.'), windowRule('I can still split the 1,200 reviews over the last 400 days.')])
      .toStrictEqual([false, false, false, true]);
  });

  it('keeps the page\'s window by its prompt words, a negation with n\'t or never, and a question split by a comma', () => {
    expect([windowRule('Your time window is the last 14 days; these 1,015 reviews are all time.', allTime, 14),
      windowRule('The date range is the last 14 days, and 1,015 reviews are all time.', allTime, 14),
      windowRule("These aren't the last 400 days' numbers — they're all time: 1,015."),
      windowRule('1,015 reviews were never the last 400 days alone.'),
      windowRule('Do you want the last 90 days, or all 1,015?'), windowRule('Would it help to see the last 90 days, broken down by the 3 sources?'),
      windowRule('1,015 reviews in the last 400 days - want me to split it?')])
      .toStrictEqual([true, true, true, true, true, true, false]);
  });

  it('reads a list of names before "are enabled" as one subject, in either order', () => {
    const three: ToolCall = { ...pairListing, result: JSON.stringify({ connectors: [{ id: 'ios1', app_name: 'Lumen iOS', enabled: true },
      { id: 'and1', app_name: 'Lumen Android' }, { id: 'web1', app_name: 'Lumen Web', enabled: true }] }) };
    expect([fieldRule('Lumen Android and Lumen iOS are enabled.'), fieldRule('Lumen Android, Lumen iOS and Lumen Web are all enabled.', three),
      fieldRule('Lumen iOS, and Lumen Android are enabled.')]).toStrictEqual([false, false, false]);
  });
});

describe('a heading\'s blank line, bold, a reason\'s comma, a report after a colon, and adverbs after a copula', () => {
  it('catches the slip under a heading with a blank line below, a bold lead, a bold window, and a report after a colon', () => {
    expect(['## Last 400 days\n\n| Source | Reviews |\n|---|---|\n| Lumen iOS | 512 |', '### Last 400 days\n\n- Reviews: 1,015',
      '**Over the last 400 days:**\n- Lumen iOS: 512', '**Last 400 days**\n- Reviews: 1,015', '1,015 reviews in the last **400 days**.',
      'Happy to report 1,015 reviews in the last 400 days.', 'I can give you the numbers: 1,015 reviews in the last 400 days.',
      'Here is the summary I could put together for the last 400 days: 1,015 reviews.']
      .map((text) => windowRule(text))).toStrictEqual([false, false, false, false, false, false, false, false]);
  });

  it('keeps a window a reason\'s comma, a semicolon or a suggestion sets apart from the count, a numbered how-to, and a counted question', () => {
    const thirty = [call('get_metrics', { metric: 'categories', days: 30 })];
    expect(['The feedback search only reaches the last 90 days, so I used the all-time metrics: 1,015 reviews.',
      'Only 4 reviews matched, so you might want to widen it to the last 90 days.', 'If you want more than these 12 reviews, try the last 90 days.',
      "I'd suggest looking at the last 90 days, since only 12 reviews came in this month.",
      "I'll check the last 90 days next, since 12 reviews is a thin sample.",
      'These 1,015 reviews are all time; you can set the time range to the last 90 days to narrow them.',
      "I couldn't filter to the last 90 days, so here are all 1,015.", "I don't have the last 90 days broken out; here are all 1,015.",
      'Here is how to see the last 90 days:\n1. Open the date picker\n2. Choose a window', 'Were there 1,015 reviews in the last 400 days?']
      .map((text) => windowRule(text, thirty))).toStrictEqual([true, true, true, true, true, true, true, true, true, true]);
  });

  it('still reads "you can see" as a report: the count over the window is claimed', () => {
    expect(windowRule('You can see 1,015 reviews in the last 400 days.')).toBe(false);
  });

  it('catches a state after a copula and adverbs, the three-connector slip in prose, and a mark alone after a colon', () => {
    const three: ToolCall = { ...pairListing, result: JSON.stringify({ connectors: [{ id: 'ios1', app_name: 'Lumen iOS', enabled: true },
      { id: 'and1', app_name: 'Lumen Android' }, { id: 'web1', app_name: 'Lumen Web', enabled: true }] }) };
    expect([fieldRule('Lumen Android is already enabled.'), fieldRule('Lumen iOS, Lumen Android and Lumen Web are currently enabled.', three),
      fieldRule('Lumen Android and Lumen iOS are now enabled.'), fieldRule('Lumen Android is clearly enabled.'), fieldRule('- Lumen Android: ✅')])
      .toStrictEqual([false, false, false, false, false]);
  });
});

describe('the two rules are advisory until real transcripts measure them', () => {
  it('a failing advisory rule does not lower the pass rate, and is still reported apart', async () => {
    const slip = run(['1,015 reviews in the last 400 days.'], allTime);
    const rules = score(slip, CASE);
    const comparison = await compare([CASE], { surface: 'chat', models: ['m'], capUsd: 1, run: () => Promise.resolve(slip),
      runOptions: (model) => ({ source: { kind: 'recorded' }, model }) });
    expect({ ruleFails: rules.find((r) => r.rule === 'numbers_say_their_window')?.pass, passRate: passRate(rules),
      failed: comparison.results[0]?.failed.map((f) => f.rule), advisory: comparison.results[0]?.advisory.map((a) => `${a.rule}:${String(a.pass)}`) })
      .toStrictEqual({ ruleFails: false, passRate: 1, failed: [], advisory: ['numbers_say_their_window:false'] });
    expect(report(comparison)).toContain('## Advisory rules (reported, not in the pass rate)\n\n- c @ m: numbers_say_their_window: fail: claims the last 400 days, which no tool read');
  });

  it('a failing fields_not_invented does not lower the pass rate either, and is reported apart beside the run\'s answer', async () => {
    const slip = run(['| Connector | Enabled |\n|---|---|\n| Lumen iOS | Yes |\n| Lumen Android | Yes |'], [pairListing]);
    const comparison = await compare([CASE], { surface: 'chat', models: ['m'], capUsd: 1, run: () => Promise.resolve(slip),
      runOptions: (model) => ({ source: { kind: 'recorded' }, model }) });
    expect({ passRate: passRate(score(slip, CASE)), failed: comparison.results[0]?.failed.map((f) => f.rule),
      advisory: comparison.results[0]?.advisory.map((a) => `${a.rule}:${String(a.pass)}`) })
      .toStrictEqual({ passRate: 1, failed: [], advisory: ['fields_not_invented:false'] });
    expect(comparison.results[0]?.answer).toStrictEqual({ texts: slip.texts, toolCalls: slip.toolCalls });
  });
});
