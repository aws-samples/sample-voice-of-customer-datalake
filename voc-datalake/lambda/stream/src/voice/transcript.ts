/**
 * The conversation's text as it happens: the turns the transcript document is made of (lambda/shared/
 * voice_transcripts.py reads them at finalize), the captions' text, and the history a rollover replays.
 *
 * - A turn is the person's words (the model's ASR of them) or the persona's answer. The persona's text comes twice:
 *   SPECULATIVE before it is spoken, FINAL for what was actually said (it follows playback, one FINAL segment for each
 *   SPECULATIVE one). The turn's text is its FINAL segments, then the SPECULATIVE ones those have not covered yet
 *   (7.71.02: a turn's last sentences may never get their FINAL text before the turn closes or the session ends, as on
 *   the b- deployment), else its SPECULATIVE text alone. A turn the person spoke over (`interrupted`) keeps only what
 *   was said: its FINAL segments (its SPECULATIVE ones only when none came). The FINAL caption carries that text.
 * - Citations: the ids a turn's citation call answered (turn-citations.ts), kept only when the evidence pack holds
 *   them (the focus groups' rule: an answer can only cite a review the pack held). A `[fb:<id>]` the model writes in
 *   its text anyway is moved to the turn's citations the same way and removed from the text (`keepCitations`), so no
 *   id is read aloud or shown. Text shaped like a tool call is dropped from the turn's joined text (tool-shaped.ts),
 *   so one split across two text events goes too.
 *   A turn whose call was not made for the cost caps (8.00.00) is marked `citations_skipped`, and the transcript
 *   document says so on it (lambda/shared/voice_transcripts.py).
 *   What a caption or a citation says stays within the wire schema's bounds (protocol.ts `MAX_CAPTION_CHARS`, the
 *   ellipsis of a clipped one included, and `MAX_CITED_IDS` at a time).
 * - A rollover (`keepPartial`): the old stream's FINAL text of the turn just spoken never arrives, so the persona's
 *   SPECULATIVE segments past its FINAL ones are kept as said (never for a turn the person spoke over).
 * - Parts: every turn but the latest is settled once a newer one starts (and every turn at the end); settled turns
 *   are taken once each, for one write-once part.
 * - No audio is ever kept: only this text.
 */
import { citedIds, keepCitations } from '../assistant/runtime/focus-group-prompts.js';
import { clip } from '../assistant/tools/format.js';
import { MAX_CAPTION_CHARS, MAX_CITED_IDS } from './protocol.js';
import type { HistoryEntry } from './sonic-events.js';
import { withoutToolShaped } from './tool-shaped.js';

type Role = 'user' | 'assistant';

/** One turn as a transcript part stores it (`citations_skipped`, 8.00.00: its citation call was not made, its cost
 *  would have passed the session's or the month's cap; present only then). */
export interface TranscriptTurn {
  role: Role;
  text: string;
  at: string;
  interrupted: boolean;
  feedback_ids: string[];
  citations_skipped?: true;
}

interface Turn {
  readonly turn: number;
  readonly role: Role;
  readonly at: string;
  final: string[];
  speculative: string[];
  interrupted: boolean;
  feedbackIds: string[];
  citationsSkipped: boolean;
}

/** What a turn whose citation call was not made carries. */
const SKIPPED_MARK: Pick<TranscriptTurn, 'citations_skipped'> = { citations_skipped: true };

/** A session's turns at most (a 15-minute interview has far fewer); later ones are captioned, not kept. */
const MAX_TURNS = 400;
/** The cited ids one turn keeps at most (its citation calls' and any `[fb:<id>]` markers' together). */
const MAX_TURN_CITATIONS = 20;
/** Nova Sonic's chat history: at most 200 KB in all and 50 KB per text block (S-15 findings, section 2). */
const MAX_HISTORY_BYTES = 200 * 1024;
const MAX_HISTORY_ENTRY_BYTES = 50 * 1024;

/** The turn's words as one caption: clipped so that, with its ellipsis, it is at most `MAX_CAPTION_CHARS`. */
function joined(words: readonly string[]): string {
  return clip(withoutToolShaped(words.join(' ')).replaceAll(/\s+/gu, ' ').trim(), MAX_CAPTION_CHARS - 1);
}

/** The turn's words as said (see the module docstring): its FINAL segments and, unless the person spoke over it, the
 *  SPECULATIVE segments past them. */
function spoken(turn: Turn): readonly string[] {
  if (turn.final.length === 0) return turn.speculative;
  return turn.interrupted ? turn.final : [...turn.final, ...turn.speculative.slice(turn.final.length)];
}

function textOf(turn: Turn): string {
  return joined(spoken(turn));
}

export class Transcript {
  private readonly turns: Turn[] = [];
  private taken = 0;
  /** The turns whose citation calls are out, each with how many: held back from a part until they settle. */
  private readonly pending = new Map<number, number>();
  /** What `settled()` waits on: resolved once no call is out. */
  private waiters: (() => void)[] = [];

  constructor(private readonly packIds: ReadonlySet<string>, private readonly now: () => string) {}

  /** The turn `role` is speaking in: the current one, or a new one when the other side spoke last. */
  private turnFor(role: Role): Turn | undefined {
    const last = this.turns.at(-1);
    if (last?.role === role) return last;
    if (this.turns.length >= MAX_TURNS) return undefined;
    const turn: Turn = {
      turn: this.turns.length + 1, role, at: this.now(), final: [], speculative: [], interrupted: false, feedbackIds: [],
      citationsSkipped: false,
    };
    this.turns.push(turn);
    return turn;
  }

  /** The person's words; the turn number and its text so far (undefined past MAX_TURNS). */
  userText(text: string): { turn: number; text: string } | undefined {
    const turn = this.turnFor('user');
    if (turn === undefined) return undefined;
    turn.final.push(text);
    return { turn: turn.turn, text: textOf(turn) };
  }

  /** The persona's words at a stage, any citation markers moved to its citations; its turn and text at that stage. */
  assistantText(text: string, stage: 'speculative' | 'final'): { turn: number; text: string; cited: string[] } | undefined {
    const turn = this.turnFor('assistant');
    if (turn === undefined) return undefined;
    const cited = this.addCitations(turn, citedIds(text));
    const spoken = keepCitations(text, new Set());
    if (stage === 'final') turn.final.push(spoken);
    else turn.speculative.push(spoken);
    return { turn: turn.turn, text: stage === 'final' ? textOf(turn) : joined(turn.speculative), cited };
  }

  /** The ids of `ids` the pack holds and the turn did not cite yet, now cited (at most one citation message's). */
  private addCitations(turn: Turn, ids: readonly string[]): string[] {
    const added = [...new Set(ids)].filter((id) => this.packIds.has(id) && !turn.feedbackIds.includes(id))
      .slice(0, Math.min(MAX_CITED_IDS, MAX_TURN_CITATIONS - turn.feedbackIds.length));
    turn.feedbackIds = [...turn.feedbackIds, ...added];
    return added;
  }

  /** The persona turn `turn`'s text as said ('' for another side's turn or none). */
  turnText(turn: number): string {
    const found = this.turns[turn - 1];
    return found?.role === 'assistant' ? textOf(found) : '';
  }

  /** A citation call is out for the persona turn `turn`: a part holds it back, and every later turn, until it
   *  settles. */
  expectCitation(turn: number): void {
    this.pending.set(turn, (this.pending.get(turn) ?? 0) + 1);
  }

  /** The ids a citation call answered for the persona turn `turn`: the pack's ones it did not cite yet, now cited. */
  citeTurn(turn: number, ids: readonly string[]): string[] {
    const found = this.turns[turn - 1];
    return found?.role === 'assistant' ? this.addCitations(found, ids) : [];
  }

  /** The persona turn `turn`'s citation call was not made: its cost would have passed a cap (the turn says so). */
  skipCitations(turn: number): void {
    const found = this.turns[turn - 1];
    if (found?.role === 'assistant') found.citationsSkipped = true;
  }

  /** One citation call for `turn` is over (answered, empty or failed). */
  settle(turn: number): void {
    const left = (this.pending.get(turn) ?? 0) - 1;
    if (left > 0) {
      this.pending.set(turn, left);
      return;
    }
    this.pending.delete(turn);
    if (this.pending.size > 0) return;
    const waiting = this.waiters;
    this.waiters = [];
    for (const resolve of waiting) resolve();
  }

  /** Resolved once no citation call is out (each is bounded: turn-citations.ts). */
  settled(): Promise<void> {
    if (this.pending.size === 0) return Promise.resolve();
    return new Promise((resolve) => { this.waiters.push(resolve); });
  }

  /** The number of the latest turn, if any. */
  lastTurn(): number | undefined {
    return this.turns.at(-1)?.turn;
  }

  /** A rollover: the persona's latest turn keeps the SPECULATIVE segments its FINAL text has not covered as FINAL
   *  (unless the person spoke over it: those were never said), so a new stream's segments of the same turn line up
   *  with its own. */
  keepPartial(): void {
    const last = this.turns.at(-1);
    if (last?.role !== 'assistant' || last.interrupted) return;
    last.final = [...last.final, ...last.speculative.slice(last.final.length)];
  }

  /** Barge-in: the persona's current turn was cut short. */
  interrupt(): void {
    const last = this.turns.at(-1);
    if (last?.role === 'assistant') last.interrupted = true;
  }

  /** The turns settled since the last call (every one when `all`), each taken once, as a part stores them. */
  take(all: boolean): TranscriptTurn[] {
    const open = Math.max(this.taken, this.turns.length - 1);
    const held = Math.min(open, ...[...this.pending.keys()].map((turn) => turn - 1)
      .filter((index) => index >= this.taken));
    const until = all ? this.turns.length : held;
    const settled = this.turns.slice(this.taken, until);
    this.taken = until;
    return settled.map((turn): TranscriptTurn => ({
      role: turn.role, text: textOf(turn), at: turn.at, interrupted: turn.interrupted, feedback_ids: turn.feedbackIds,
      ...(turn.citationsSkipped ? SKIPPED_MARK : {}),
    })).filter((turn) => turn.text !== '' || turn.feedback_ids.length > 0);
  }

  /** The conversation so far as a new stream's chat history: newest kept within Nova Sonic's limits, starting with
   *  the person (the oldest turns are dropped first). */
  history(): HistoryEntry[] {
    const entries = this.turns.map((turn): HistoryEntry => ({
      role: turn.role === 'user' ? 'USER' : 'ASSISTANT',
      text: Buffer.from(textOf(turn)).subarray(0, MAX_HISTORY_ENTRY_BYTES).toString('utf8'),
    })).filter((entry) => entry.text !== '');
    const kept = entries.reduceRight<{ entries: HistoryEntry[]; bytes: number }>((acc, entry) => {
      const bytes = acc.bytes + Buffer.byteLength(entry.text);
      return bytes > MAX_HISTORY_BYTES || acc.bytes < 0 ? { entries: acc.entries, bytes: -1 } : { entries: [entry, ...acc.entries], bytes };
    }, { entries: [], bytes: 0 }).entries;
    const firstUser = kept.findIndex((entry) => entry.role === 'USER');
    return firstUser < 0 ? [] : kept.slice(firstUser);
  }
}
