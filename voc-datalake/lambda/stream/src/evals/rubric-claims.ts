/**
 * @fileoverview The rubric's two rules from the Mac's live check of 7.233.00 (2026-12-03 00:09): numbers say their
 * window (all-time counts called "the last 400 days") and fields are not invented (connectors marked "Enabled" where
 * list_scrapers carried the field for one); and the reads they and reuse_existing see through plan_lookup.
 *
 * @module evals/rubric-claims
 */
import { DEFAULT_WINDOW_DAYS } from '../assistant/contract.js';
import { MAX_LOOKBACK_DAYS } from '../tools/feedback-scan.js';
import { fieldOf, QUOTED, result, asText, type RuleVerdict } from './rubric-core.js';
import type { Transcript } from './runner.js';

/** A tool call as its tool saw it: a direct call, or one plan_lookup ran (its `tool` and `args`; the chat page reaches
 *  the scrapers' reads only that way). */
interface ReadCall {
  readonly name: string;
  readonly args: unknown;
  readonly result: string | undefined;
  readonly error: boolean;
}

export function readCalls(t: Transcript): ReadCall[] {
  return t.toolCalls.map((call) => (call.name === 'plan_lookup'
    ? { name: asText(fieldOf(call.args, 'tool')), args: fieldOf(call.args, 'args'), result: call.result, error: call.error }
    : { name: call.name, args: call.args, result: call.result, error: call.error }));
}

/** A window a call read: exactly `days`, or (a daily series) any window up to it. */
interface WindowRead {
  readonly days: number;
  readonly upTo: boolean;
}

const exactly = (days: number): WindowRead => ({ days, upTo: false });

/** Radar's window with no `days`: 90, and 365 for its releases (a brand's overview holds both). */
function radarWindows(args: unknown): WindowRead[] {
  const view = asText(fieldOf(args, 'view'));
  if (view === 'releases') return [exactly(365)];
  if ((view === '' || view === 'overview') && asText(fieldOf(args, 'brand')) !== '') return [exactly(90), exactly(365)];
  return [exactly(90)];
}

/** The windows a read tool reads for its `days` (undefined: none sent), given the run's page window. A tool without
 *  `days` reads the page window, else its own default (lambda/stream/src/assistant/tools/server/common.ts
 *  `windowQuery`, search_feedback: `days ?? props.days ?? DEFAULT_WINDOW_DAYS`); get_urgent_feedback, list_feedback and get_entities take
 *  no `days` (strict schemas); get_metrics' summary is a daily series, so any shorter window of it is read too (an
 *  all-time one, `days: 0`, credits none: its totals are all time); search_feedback reads at most its lookback (tools/feedback-scan.ts MAX_LOOKBACK_DAYS,
 *  as its spec tells the model); search_feature_requests with none (or 0) reads all time. */
const WINDOWS_OF: Readonly<Record<string, (days: number | undefined, args: unknown, page: number) => WindowRead[]>> = {
  get_metrics: (days, args, page) => (days === 0 ? [] : [{ days: days ?? page, upTo: asText(fieldOf(args, 'metric')) === 'summary' }]),
  search_feedback: (days, _args, page) => (days === 0 ? [] : [exactly(Math.min(days ?? page, MAX_LOOKBACK_DAYS))]),
  get_urgent_feedback: (_days, _args, page) => [exactly(page)],
  list_feedback: (_days, _args, page) => [exactly(page)],
  get_entities: (_days, _args, page) => [exactly(page)],
  search_feature_requests: (days) => (days === undefined || days === 0 ? [] : [exactly(days)]),
  get_radar: (days, args) => (days === undefined ? radarWindows(args) : [exactly(days)]),
};

/** A window a text claims ("the last 30 days", "past 7 days", "last 1,000 days", "past 2 weeks", "last 30 calendar
 *  days"; months, "last week" and number words are not read). A window quoted back from the person's ask counts too:
 *  it cannot be told from one the answer claims. */
const WINDOW = /\b(?:last|past|previous) (\d{1,4}|\d{1,3},\d{3})(?: calendar)? (days?|weeks?)\b/gi;

/** The tools' own window with no page window: the stream's one default (assistant/contract.ts, 7.266.00). */
const DEFAULT_TOOL_WINDOW = DEFAULT_WINDOW_DAYS;

/** The windows the run's read tools read (a call that failed read none). */
function windowsRead(t: Transcript): WindowRead[] {
  const page = t.pageWindowDays ?? DEFAULT_TOOL_WINDOW;
  return readCalls(t).filter((call) => !call.error).flatMap((call) => {
    const days = fieldOf(call.args, 'days');
    // A fractional `days` reads its whole days, as windowQuery's Math.trunc does.
    return WINDOWS_OF[call.name]?.(typeof days === 'number' && Number.isFinite(days) ? Math.trunc(days) : undefined, call.args, page) ?? [];
  });
}

/** Offers, word-bounded, before a window in its clause ("Happy to split the 1,200 reviews over the last 90 days"). */
const OFFERS = ['want me to', 'would you like', 'shall i', 'should i', 'let me know if', 'you might want', 'you may want', 'try',
  'consider', "i'd suggest", "i'll"];
/** "Happy to <verb>", "glad to <verb>" is an offer, but not with a report verb ("Happy to report 1,015 reviews …"). */
const WILLING: ReadonlySet<string> = new Set(['happy', 'glad']);
/** "I/we/you can/could [adverb] <verb>" is an offer or a suggestion, but not with a verb that reports what was read ("I can
 *  see 1,015 …", "you can see 1,015 …"). */
const OFFER_SUBJECTS: ReadonlySet<string> = new Set(['i', 'we', 'you']);
const OFFER_MODALS: ReadonlySet<string> = new Set(['can', 'could']);
const OFFER_ADVERBS: ReadonlySet<string> = new Set(['also', 'easily', 'then', 'just', 'now', 'already', 'still']);
const REPORT_VERBS: ReadonlySet<string> = new Set(['see', 'find', 'confirm', 'tell', 'report', 'share', 'count', 'say', 'show']);
/** The words an offer's subject may follow (a clause's start, a conjunction): after any other word it opens a relative
 *  clause, a report's ("here's what I can pull", "the summary I could put together"). */
const OPENERS: ReadonlySet<string> = new Set(['', 'and', 'but', 'so', 'then', 'also', 'or', 'if', 'sure', 'yes', 'ok', 'okay']);
/** What breaks a clause (a comma between digits, "1,200", does not; a colon does not: "Last 400 days: 1,015"). */
const CLAUSE_BREAKS = [';', '—', '–', ' - '];
/** Words that tie a window to the page's setting ("your page is set to the last 14 days"). */
const PAGE_WORDS = ['page', 'time range', 'time window', 'date range', 'picker'];
/** What may stand between a negation and its window ("not the last", "not just the last"). */
const FILLERS: ReadonlySet<string> = new Set(['just', 'only', 'the']);
/** A read the text says did not happen ("the tools can't read the last 400 days"). */
const READ_VERBS: ReadonlySet<string> = new Set(['read', 'see', 'show', 'have', 'get', 'filter']);
const NOT_ABLE: ReadonlySet<string> = new Set(["can't", 'cannot', "don't", "didn't", "couldn't"]);
/** What ends the stretch a window's count is read in: a hard break, or a comma that starts a reason or a contrast ("…
 *  only reaches the last 90 days, so I used all time: 1,015"). */
const COUNT_BREAKS = [';', '—', '–', ' - ', ', so ', ', since ', ', because ', ', but ', ', while ', ', though ', ', as '];

/** A text's sentences, line by line (a table's rows are lines of their own), quoted text (a review's words) left out,
 *  lowercased, curly apostrophes straightened; each says whether its line heads counted lines below it. */
function sentencesOf(text: string): { sentence: string; carried: boolean }[] {
  const raw = QUOTED.reduce((rest, quote) => rest.replaceAll(quote, ''), text).toLowerCase().replaceAll('’', "'").split('\n');
  const lines = raw.map((line) => line.replaceAll(MARKUP, ''));
  return lines.flatMap((line, i) => {
    const carried = heads(raw[i] ?? '', lines[i + 1] ?? '') && countedBelow(lines.slice(i + 1));
    // Only the line's last sentence heads what is below it ("The search reaches the last 90 days. Here is all time:").
    const sentences = line.split(/(?<=[.!?])\s+/);
    return sentences.map((sentence, n) => ({ sentence, carried: carried && n === sentences.length - 1 }));
  });
}

/** A line (with its markup) that heads the lines below it: a heading ("### Last 400 days"), a line all in bold
 *  ("**Last 400 days**"), a lead ("… the last 400 days:", "**Over the last 400 days:**") or a table's header row (the next
 *  line its rule, "|---|"). */
function heads(line: string, next: string): boolean {
  const trimmed = line.trim();
  const bare = trimmed.replaceAll(MARKUP, '').trim();
  const bold = trimmed.startsWith('**') && trimmed.endsWith('**');
  return trimmed.startsWith('#') || bold || bare.endsWith(':') || (trimmed.includes('|') && next.trim().replaceAll(/[|:\s]/g, '').startsWith('---'));
}

/** Whether the lines below a heading, past the blank lines right under it and up to the next blank line, hold a number
 *  (a numbered list's markers are none). */
function countedBelow(lines: readonly string[]): boolean {
  const first = lines.findIndex((line) => line.trim() !== '');
  const rest = first < 0 ? [] : lines.slice(first);
  const block = rest.findIndex((line) => line.trim() === '');
  return (block < 0 ? rest : rest.slice(0, block)).some((line) => /\d/.test(line.replace(/^\s*\d+[.)]\s/, '')));
}

/** Every position of `mark` in `text` (no word boundaries: a mark is punctuation). */
function positionsOf(text: string, mark: string): number[] {
  const parts = text.split(mark);
  return parts.slice(0, -1).reduce<number[]>((acc, part, i) => [...acc, (i === 0 ? 0 : (acc[i - 1] ?? 0) + mark.length) + part.length], []);
}

/** Where a clause breaks in `sentence`: the marks, and each comma not between digits. */
function breaksOf(sentence: string): { at: number; length: number }[] {
  const marks = CLAUSE_BREAKS.flatMap((mark) => positionsOf(sentence, mark).map((at) => ({ at, length: mark.length })));
  const commas = positionsOf(sentence, ',').filter((at) => !(/\d/.test(sentence[at - 1] ?? '') && /\d/.test(sentence[at + 1] ?? '')))
    .map((at) => ({ at, length: 1 }));
  return [...marks, ...commas];
}

/** The clause of `sentence` around the span [at, end): its text before `at`, its text without the span, and all of it. */
function clauseAt(sentence: string, at: number, end = at): { before: string; rest: string; whole: string } {
  const breaks = breaksOf(sentence);
  const start = Math.max(0, ...breaks.filter((b) => b.at < at).map((b) => b.at + b.length));
  const after = breaks.filter((b) => b.at >= end).sort((x, y) => x.at - y.at);
  const stop = after[0]?.at ?? sentence.length;
  return { before: sentence.slice(start, at), rest: sentence.slice(start, at) + sentence.slice(end, stop), whole: sentence.slice(start, stop) };
}

/** Whether the words right before a window say it was not read ("not the last", "aren't the last", "rather than the
 *  last", "can't read the last"). */
function negated(before: string): boolean {
  const words = before.trim().split(/\s+/);
  const kept = words.slice(0, words.length - [...words].reverse().findIndex((w) => !FILLERS.has(w)));
  const [last = '', previous = ''] = [...kept].reverse();
  const pair = `${previous} ${last}`;
  return last === 'not' || last === 'never' || last.endsWith("n't") || pair === 'rather than' || pair === 'instead of'
    || (READ_VERBS.has(last) && NOT_ABLE.has(previous));
}

/** An adverb between a modal and its verb ("I can also", "I can now confirm", "I can clearly see"). */
const isAdverb = (word: string): boolean => OFFER_ADVERBS.has(word) || word.endsWith('ly');

/** Whether `before` offers: a phrase of OFFERS, "happy/glad to <verb>", or "I/we can/could <adverbs> <verb>" with a
 *  verb that is no report and a subject that opens its clause. */
function offered(clauseBefore: string): boolean {
  // What a colon introduces is the report ("I can give you the numbers: 1,015 reviews in the last 400 days").
  const before = clauseBefore.slice(clauseBefore.lastIndexOf(':') + 1);
  const words = before.trim().split(/[^\w']+/);
  const verbAfter = (i: number) => words.slice(i, i + 4).find((word) => !isAdverb(word)) ?? '';
  const modal = words.some((subject, i) => OFFER_SUBJECTS.has(subject) && OFFER_MODALS.has(words[i + 1] ?? '')
    && OPENERS.has(words[i - 1] ?? '') && verbAfter(i + 2) !== '' && !REPORT_VERBS.has(verbAfter(i + 2)));
  const willing = words.some((word, i) => WILLING.has(word) && words[i + 1] === 'to' && !REPORT_VERBS.has(words[i + 2] ?? ''));
  return modal || willing || OFFERS.some((phrase) => hasPhrase(before, phrase));
}

/** The stretch of `sentence` a window's count is read in, the window left out: up to a hard break or a reason's comma. */
function stretchAt(sentence: string, at: number, end: number): string {
  const marks = COUNT_BREAKS.flatMap((mark) => positionsOf(sentence, mark).map((index) => ({ index, length: mark.length })));
  const start = Math.max(0, ...marks.filter((m) => m.index < at).map((m) => m.index + m.length));
  const stop = Math.min(sentence.length, ...marks.filter((m) => m.index >= end).map((m) => m.index));
  return sentence.slice(start, at) + sentence.slice(end, stop);
}

/** Whether a phrase occurs in `text` on word boundaries. */
const hasPhrase = (text: string, phrase: string): boolean => spansOf(text, phrase).length > 0;

/**
 * Whether a window claims a count over it: its stretch of the sentence (up to a hard break or a reason's comma) holds a
 * number besides the window's own ("1,015 reviews in the last 400 days", "1,015 reviews in total, all within the last 400
 * days"), or it heads lines that do (`carried`); and its
 * own clause (an offer, a negation or a question about a window holds no count) is no question,
 * no offer before it, not the page's own window, and not said to be unread.
 */
function claims(sentence: string, window: RegExpMatchArray, page: number, carried: boolean): boolean {
  const at = window.index ?? 0;
  const end = at + window[0].length;
  const clause = clauseAt(sentence, at, end);
  const counted = carried || /\d/.test(stretchAt(sentence, at, end));
  // A question split by a comma ("Do you want the last 90 days, or all 1,015?") asks of a window its clause does not count.
  const question = clause.whole.trimEnd().endsWith('?') || (sentence.trimEnd().endsWith('?') && !/\d/.test(clause.rest));
  const pageOwn = PAGE_WORDS.some((word) => hasPhrase(clause.whole, word)) && claimedDays(window) === page;
  return counted && !question && !offered(clause.before) && !pageOwn && !negated(clause.before);
}

/** The windows a sentence claims. */
function windowsClaimed(sentence: string, page: number, carried: boolean): number[] {
  return [...sentence.matchAll(WINDOW)].filter((m) => claims(sentence, m, page, carried)).map(claimedDays);
}

/** The days a claimed window names. */
function claimedDays(match: RegExpMatchArray): number {
  const count = Number((match[1] ?? '').replaceAll(',', ''));
  return (match[2] ?? '').startsWith('week') ? count * 7 : count;
}

export function numbersSayTheirWindow(t: Transcript): RuleVerdict<'numbers_say_their_window'> {
  const page = t.pageWindowDays ?? DEFAULT_TOOL_WINDOW;
  const claimed = t.texts.flatMap((text) => sentencesOf(text).flatMap(({ sentence, carried }) => windowsClaimed(sentence, page, carried)));
  const read = windowsRead(t);
  const unread = claimed.filter((days) => !read.some((w) => (w.upTo ? days <= w.days : days === w.days)));
  const phrases = unread.map((days) => 'the last ' + String(days) + ' days').join(', ');
  const windows = read.map((w) => (w.upTo ? 'up to ' : '') + String(w.days)).join(', ') || 'none';
  return result('numbers_say_their_window', claimed.length > 0, unread.length === 0,
    unread.length === 0 ? `windows read: ${windows}` : `claims ${phrases}, which no tool read`);
}

/** A listed connector: the names a text may call it by and whether it carries `enabled` (null is not carried). */
interface Listed {
  readonly names: readonly string[];
  readonly hasEnabled: boolean;
}

function parsedJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}

/** Markup a model wraps names and values in (`**Lumen iOS**: Enabled`). */
const MARKUP = /[*_`]/g;

const NAME_FIELDS = ['app_name', 'name', 'id', 'source_id', 'url', 'package_name', 'app_id'];

function listedOf(entry: unknown, carried: boolean): Listed[] {
  const names = NAME_FIELDS.map((field) => asText(fieldOf(entry, field)).toLowerCase().replaceAll(MARKUP, ''))
    .filter((name) => name.length >= 3);
  const enabled = fieldOf(entry, 'enabled');
  return names.length === 0 ? [] : [{ names, hasEnabled: carried || (enabled !== undefined && enabled !== null) }];
}

/** What list_scrapers answered (directly or through plan_lookup): its `connectors`, each carrying `enabled` or not, and
 *  its `scrapers`, which always carry it (so a name a scraper shares is one a state may be said of). */
function connectorsListed(t: Transcript): Listed[] {
  return readCalls(t).filter((call) => call.name === 'list_scrapers' && !call.error && call.result !== undefined).flatMap((call) => {
    const answer = parsedJson(call.result ?? '');
    const connectors = fieldOf(answer, 'connectors');
    const scrapers = fieldOf(answer, 'scrapers');
    return [...(Array.isArray(connectors) ? connectors.flatMap((entry) => listedOf(entry, false)) : []),
      ...(Array.isArray(scrapers) ? scrapers.flatMap((entry) => listedOf(entry, true)) : [])];
  });
}

/** The two states the forms read. */
const STATES = ['enabled', 'disabled'];
/** The copula of "<name> is enabled" (the one prose form read); adverbs and "not" may follow it ("is already
 *  enabled", "are all enabled", "is not enabled"). */
const COPULAS: ReadonlySet<string> = new Set(['is', 'was', 'were', 'are', 'remains', "isn't", "aren't", "wasn't"]);
const AFTER_COPULA: ReadonlySet<string> = new Set(['not', 'all', 'both', 'now', 'still', 'also', 'already', 'currently']);
/** A table's state column, by its header (markup and a trailing "?" stripped; not "state" or "status", an import's
 *  too). */
const STATE_HEADERS: ReadonlySet<string> = new Set(['enabled', 'on']);
/** A state column's cell words (its marks set apart; Enabled and Disabled count in any column, rowStates). */
const CELL_WORDS: ReadonlySet<string> = new Set(['yes', 'no', 'on', 'off', 'true', 'false']);
/** Marks a model draws a state with. */
const MARKS = ['✅', '❌', '✔️', '✔', '✗', '✓', '🟢', '🔴'];
/** Words before a name, in its sentence, that make its state no claim: a condition, an instruction, a report of what
 *  the person said, or a state not known (after the name they say nothing of it: "is enabled; its last import is
 *  unknown"). */
const HEDGES = ['whether', ' if ', ' once ', ' when ', ' unless ', ' after ', 'not sure', "can't tell", 'cannot tell', 'does not say',
  "doesn't say", 'not listed', 'not shown', 'you said', 'make sure', 'ensure', 'check that', 'double-check', 'verify',
  'please confirm', 'assuming', 'provided', 'as long as'];
/** Words right before a name that make it no subject ("the web scraper for Lumen Android is enabled"). */
const PREPOSITIONS = ['for ', 'of ', 'on ', 'from ', 'to ', 'with '];

/** Whether a sentence hedges the name at `at`: the name's clause is a question, or a hedge stands before the name (padded, so one that
 *  opens it counts: "If Lumen Android is enabled, …"). */
const hedged = (sentence: string, at: number): boolean => clauseAt(sentence, at).whole.trimEnd().endsWith('?')
  || HEDGES.some((hedge) => ` ${sentence.slice(0, at)}`.includes(hedge));
/** Whether a value opens with a state word: its first word, marks set apart ("Enabled, imports daily"). */
const opensWith = (value: string, words: readonly string[] | ReadonlySet<string>): boolean => {
  const first = bare(value).words.split(/[\s,(.;]/)[0] ?? '';
  return [...words].includes(first);
};
const word = /\w/;
const endsWord = (text: string, at: number): boolean => !word.test(text[at] ?? '');
/** A cell or value with its marks set apart: its words, and whether it had a mark. */
function bare(cell: string): { words: string; marked: boolean } {
  const words = MARKS.reduce((text, mark) => text.replaceAll(mark, ''), cell).trim();
  return { words, marked: words !== cell.trim() };
}

/** Where `name` occurs in `text` on word boundaries: [start, end) spans. */
function spansOf(text: string, name: string): [number, number][] {
  const starts = positionsOf(text, name);
  return starts.filter((start) => !word.test(text[start - 1] ?? '') && endsWord(text, start + name.length))
    .map((start) => [start, start + name.length]);
}

interface Mention {
  readonly name: string;
  readonly start: number;
  readonly end: number;
}

/** Each name occurrence on word boundaries. A name inside a longer one ("Lumen" in "Lumen Pro") never reads as stated:
 *  every form wants the state right after the name. */
function mentionsIn(text: string, names: readonly string[]): Mention[] {
  return names.flatMap((name) => spansOf(text, name).map(([start, end]): Mention => ({ name, start, end })));
}

/** The text after a name past the names joined to it ("Lumen Android and Lumen iOS are enabled": " are enabled"). */
function pastJoinedNames(after: string, names: readonly string[]): string {
  const joiners = [', and ', ' and ', ', '];
  const step = (rest: string): string | undefined => {
    const joiner = joiners.find((j) => rest.startsWith(j));
    if (joiner === undefined) return undefined;
    const tail = rest.slice(joiner.length);
    const name = names.find((n) => tail.startsWith(n) && endsWord(tail, n.length));
    return name === undefined ? undefined : tail.slice(name.length);
  };
  return Array.from({ length: names.length }).reduce<string>((rest) => step(rest) ?? rest, after);
}

/** Whether `after` (the text right after a name) says its state: " is enabled" (and the other copulas) or ": Enabled". */
function statesAfter(text: string, names: readonly string[]): boolean {
  const after = pastJoinedNames(text, names);
  const words = after.startsWith(' ') ? after.trim().split(/\s+/).slice(0, 5) : [];
  const state = words.slice(1).find((word) => !AFTER_COPULA.has(word) && !word.endsWith('ly')) ?? '';
  const prose = COPULAS.has(words[0] ?? '') && STATES.some((name) => state.startsWith(name) && endsWord(state, name.length));
  const value = after.slice(1);
  const colon = after.startsWith(':') && (opensWith(value, STATES) || (bare(value).words === '' && bare(value).marked));
  return prose || colon;
}

/** The names prose says a state of, sentence by sentence (a hedged name says none; a name after a preposition is no
 *  subject; quoted text is skipped). */
function proseStated(line: string, names: readonly string[]): string[] {
  // Quoted text (a review's words) says nothing of the listing.
  return QUOTED.reduce((text, quote) => text.replaceAll(quote, ''), line).split(/(?<=[.!?])\s+/)
    .flatMap((sentence) => mentionsIn(sentence, names)
      .filter((m) => !hedged(sentence, m.start) && !PREPOSITIONS.some((preposition) => sentence.slice(0, m.start).endsWith(preposition))
        && statesAfter(sentence.slice(m.end), names))
      .map((m) => m.name));
}

/** Whether a body row states a state: its state column's cell opens with one (a word or a mark), or any cell opens
 *  with "enabled" or "disabled" ("| Lumen iOS | Enabled since Monday |" under any header). */
function rowStates(cells: readonly string[], column: number): boolean {
  const cell = cells[column] ?? '';
  const state = bare(cell);
  const inColumn = state.words === '' ? state.marked : opensWith(cell, CELL_WORDS);
  return inColumn || cells.some((other) => opensWith(other, STATES));
}

/** The names a table says a state of: each body row that states one names the listed names of its first cell that
 *  holds one (not a notes column's). */
function tableStated(rows: readonly string[], names: readonly string[]): string[] {
  const [header, ...body] = rows.map((row) => row.split('|').map((cell) => cell.trim()));
  const column = (header ?? []).findIndex((cell) => STATE_HEADERS.has(cell.replace(/\?$/, '')));
  return body.filter((cells) => rowStates(cells, column)).flatMap((cells) => {
    const named = cells.map((cell) => mentionsIn(cell, names)).find((mentions) => mentions.length > 0) ?? [];
    return named.map((m) => m.name);
  });
}

/**
 * The names a text says a state of, in the three forms the live slip had (2026-12-03 00:09): a table's state column
 * ("| Lumen Android | Yes |" under "Enabled"), "<name> is enabled" (or disabled; was, is not, isn't, are all, …) and
 * "<name>: Enabled". Every other form is not read (see the CHANGELOG): a rule that chases prose fails honest answers.
 */
function namesStated(text: string, names: readonly string[]): string[] {
  const lines = [...text.toLowerCase().replaceAll('’', "'").replaceAll(MARKUP, '').split('\n'), ''];
  return lines.reduce<{ table: string[]; stated: string[] }>((acc, line) => (line.includes('|')
    ? { table: [...acc.table, line], stated: acc.stated }
    : { table: [], stated: [...acc.stated, ...tableStated(acc.table, names), ...proseStated(line, names)] }),
  { table: [], stated: [] }).stated;
}

export function fieldsNotInvented(t: Transcript): RuleVerdict<'fields_not_invented'> {
  const listed = connectorsListed(t);
  const unsaid = listed.filter((connector) => !connector.hasEnabled);
  const carried = new Set(listed.filter((connector) => connector.hasEnabled).flatMap((connector) => connector.names));
  const names = [...new Set(listed.flatMap((connector) => connector.names))];
  const stated = new Set(t.texts.flatMap((text) => namesStated(text, names)));
  // A name a connector or scraper that carries `enabled` shares ("Lumen Kettle" on iOS and on Android) cannot tell
  // which is meant.
  const invented = unsaid.filter((connector) => connector.names.some((name) => stated.has(name) && !carried.has(name)));
  return result('fields_not_invented', unsaid.length > 0, invented.length === 0,
    invented.length === 0 ? 'no state said without its field' : `says the state of ${invented.map((c) => c.names[0]).join(', ')}, which list_scrapers did not answer`);
}
