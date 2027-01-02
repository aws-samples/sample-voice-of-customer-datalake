import { describe, expect, it } from 'vitest';

import { Conversation } from './conversation.js';
import type { RelayMessage } from './protocol.js';
import { Transcript } from './transcript.js';
import { CITATIONS_SKIPPED, type TurnCiter } from './turn-citations.js';

function conversation(citer?: TurnCiter) {
  const sent: RelayMessage[] = [];
  const results: Array<[string, Record<string, unknown>]> = [];
  const ends: string[] = [];
  const transcript = new Transcript(new Set(['fb1', 'fb2']), () => '2026-11-21T12:00:00.000Z');
  const talk = new Conversation(transcript, {
    send: (message) => { sent.push(message); },
    audio: () => { ends.push('audio'); },
    toolResult: (id, result) => { results.push([id, result]); },
    assistantTurnEnded: () => { ends.push('assistant'); },
  }, citer);
  return { talk, sent, results, ends, transcript };
}

/** The persona says `text` and finishes its spoken turn. */
function personaTurn(run: ReturnType<typeof conversation>, text: string): void {
  run.talk.handle({ kind: 'contentStart', contentId: 'a', role: 'ASSISTANT', type: 'TEXT', stage: 'final' });
  run.talk.handle({ kind: 'text', contentId: 'a', role: 'ASSISTANT', content: text });
  run.talk.handle({ kind: 'contentStart', contentId: 'v', role: 'ASSISTANT', type: 'AUDIO', stage: 'final' });
  run.talk.handle({ kind: 'contentEnd', contentId: 'v', stopReason: 'END_TURN', type: 'AUDIO' });
}

describe('Conversation', () => {
  it('takes Nova Sonic v1\'s interrupted text as barge-in, never as a caption', () => {
    const run = conversation();
    run.talk.handle({ kind: 'text', contentId: 'c', role: 'ASSISTANT', content: '{ "interrupted" : true }' });
    expect(run.sent).toStrictEqual([{ type: 'interrupted' }]);
  });

  it('reads a text\'s speaker from its block when the text names none, and ignores a speaker it does not know', () => {
    const run = conversation();
    run.talk.handle({ kind: 'contentStart', contentId: 'u', role: 'USER', type: 'TEXT', stage: 'final' });
    run.talk.handle({ kind: 'text', contentId: 'u', role: '', content: 'Hello' });
    run.talk.handle({ kind: 'text', contentId: 's', role: 'SYSTEM', content: 'Nothing' });
    expect(run.sent).toStrictEqual([{ type: 'caption', role: 'user', stage: 'final', text: 'Hello', turn: 1 }]);
  });

  it('ends the person\'s turn at their block\'s END_TURN, and nothing at a partial turn or an unknown block', () => {
    const run = conversation();
    run.talk.handle({ kind: 'contentStart', contentId: 'u', role: 'USER', type: 'TEXT', stage: 'final' });
    run.talk.handle({ kind: 'text', contentId: 'u', role: 'USER', content: 'Hi' });
    run.talk.handle({ kind: 'contentEnd', contentId: 'u', stopReason: 'END_TURN', type: 'TEXT' });
    run.talk.handle({ kind: 'contentEnd', contentId: 'gone', stopReason: 'END_TURN', type: 'AUDIO' });
    run.talk.handle({ kind: 'contentStart', contentId: 'p', role: 'ASSISTANT', type: 'TEXT', stage: 'speculative' });
    run.talk.handle({ kind: 'contentEnd', contentId: 'p', stopReason: 'PARTIAL_TURN', type: 'TEXT' });
    expect(run.sent.at(-1)).toStrictEqual({ type: 'turn_end', role: 'user', turn: 1 });
    expect(run.ends).toStrictEqual([]);
  });

  it('answers every tool use, cite included, with ok false and shows no citation for it (7.627.00)', () => {
    const run = conversation();
    run.talk.handle({ kind: 'toolUse', toolName: 'search', toolUseId: 't1', content: '{}' });
    run.talk.handle({ kind: 'toolUse', toolName: 'cite', toolUseId: 't2', content: '{"feedback_ids":["fb1"]}' });
    run.talk.handle({ kind: 'usage', totals: { speech_in: 1, speech_out: 0, text_in: 0, text_out: 0 } });
    expect([run.results, run.sent]).toStrictEqual([
      [['t1', { ok: false, error: 'unknown tool' }], ['t2', { ok: false, error: 'unknown tool' }]], []]);
  });

  it('asks for a persona turn\'s citations after it ends and shows the pack\'s ones on that turn', async () => {
    const asked: string[] = [];
    const run = conversation((text) => { asked.push(text); return Promise.resolve(['fb2']); });
    personaTurn(run, 'My parcel came very late.');
    await run.transcript.settled();
    expect([asked, run.sent.slice(-2)]).toStrictEqual([['My parcel came very late.'], [
      { type: 'turn_end', role: 'assistant', turn: 1 }, { type: 'citation', turn: 1, feedback_ids: ['fb2'] }]]);
  });

  it('never holds the turn for its citations: the turn ends before they come', () => {
    const run = conversation(() => new Promise<string[]>(() => { /* still asking */ }));
    personaTurn(run, 'Support was kind.');
    expect([run.sent.at(-1), run.ends]).toStrictEqual([{ type: 'turn_end', role: 'assistant', turn: 1 }, ['assistant']]);
  });

  it('puts a late answer on the turn it was asked for, never on a newer one, and shows nothing for an empty one',
    async () => {
    const answers: Array<(ids: string[]) => void> = [];
    const run = conversation(() => new Promise<string[]>((resolve) => { answers.push(resolve); }));
    personaTurn(run, 'My parcel came very late.');
    run.talk.handle({ kind: 'text', contentId: 'u', role: 'USER', content: 'And support?' });
    personaTurn(run, 'Support was kind.');
    answers[1]?.([]);
    answers[0]?.(['fb1']);
    await run.transcript.settled();
    const kept = run.transcript.take(true).filter((turn) => turn.role === 'assistant').map((turn) => turn.feedback_ids);
    expect([run.sent.filter((message) => message.type === 'citation'), kept])
      .toStrictEqual([[{ type: 'citation', turn: 1, feedback_ids: ['fb1'] }], [['fb1'], []]]);
  });

  it('cites a persona turn the person spoke over, on the text it kept', async () => {
    const asked: string[] = [];
    const run = conversation((text) => { asked.push(text); return Promise.resolve(['fb2']); });
    run.talk.handle({ kind: 'contentStart', contentId: 'a', role: 'ASSISTANT', type: 'TEXT', stage: 'final' });
    run.talk.handle({ kind: 'text', contentId: 'a', role: 'ASSISTANT', content: 'It took nine days.' });
    run.talk.handle({ kind: 'contentStart', contentId: 'v', role: 'ASSISTANT', type: 'AUDIO', stage: 'final' });
    run.talk.handle({ kind: 'contentEnd', contentId: 'a', stopReason: 'INTERRUPTED', type: 'TEXT' });
    run.talk.handle({ kind: 'contentEnd', contentId: 'v', stopReason: 'INTERRUPTED', type: 'AUDIO' });
    await run.transcript.settled();
    expect([asked, run.sent.at(-1)]).toStrictEqual([['It took nine days.'],
      { type: 'citation', turn: 1, feedback_ids: ['fb2'] }]);
  });

  it('marks the turn, and shows no citation, when its call was not made for the cost caps (8.00.00)', async () => {
    const run = conversation(() => Promise.resolve(CITATIONS_SKIPPED));
    personaTurn(run, 'Support was kind.');
    await run.transcript.settled();
    const [turn] = run.transcript.take(true);
    expect([run.sent.filter((message) => message.type === 'citation'), turn?.citations_skipped, turn?.feedback_ids])
      .toStrictEqual([[], true, []]);
  });

  it('asks nothing without a citer (the product interviewer, or no citation model passed the check)', () => {
    const run = conversation();
    personaTurn(run, 'Thanks, next question.');
    expect(run.sent.filter((message) => message.type === 'citation')).toStrictEqual([]);
  });

  it('never lets a tool-shaped string reach the caption (7.627.00)', () => {
    const run = conversation();
    run.talk.handle({ kind: 'text', contentId: 'a', role: 'ASSISTANT',
      content: 'It took nine days. <call name="cite">{"feedback_ids":["fb1"]}</call> Really slow.' });
    expect(run.sent).toStrictEqual([
      { type: 'caption', role: 'assistant', stage: 'final', text: 'It took nine days. Really slow.', turn: 1 }]);
  });

  it('drops a tool-shaped string split across two text events from the caption', () => {
    const run = conversation();
    run.talk.handle({ kind: 'text', contentId: 'a', role: 'ASSISTANT', content: 'It took nine days. <call name="cite">' });
    run.talk.handle({ kind: 'text', contentId: 'a', role: 'ASSISTANT',
      content: '{"feedback_ids":["fb1"]}</call> Really slow.' });
    expect(run.sent.at(-1)).toStrictEqual(
      { type: 'caption', role: 'assistant', stage: 'final', text: 'It took nine days. Really slow.', turn: 1 });
  });

  it('never shows a call\'s content while its close has not come, nor a lone closing tag, nor what follows a lone opener',
    () => {
    const run = conversation();
    run.talk.handle({ kind: 'text', contentId: 'a', role: 'ASSISTANT',
      content: 'It took nine days. <call name="cite">{"feedback_ids":' });
    const midCall = run.sent.at(-1);
    const closed = conversation();
    closed.talk.handle({ kind: 'text', contentId: 'a', role: 'ASSISTANT', content: 'Slow.</call> Really slow.' });
    const opened = conversation();
    opened.talk.handle({ kind: 'text', contentId: 'a', role: 'ASSISTANT', content: 'Slow. <parameter name="x"> fb1' });
    expect([midCall, closed.sent.at(-1), opened.sent.at(-1)].map((message) => message?.type === 'caption' && message.text))
      .toStrictEqual(['It took nine days.', 'Slow. Really slow.', 'Slow.']);
  });

  it('shows the ids a persona wrote into its text as a citation', () => {
    const run = conversation();
    run.talk.handle({ kind: 'text', contentId: 'a', role: 'ASSISTANT', content: 'Nine days [fb:fb1].' });
    expect(run.sent).toStrictEqual([
      { type: 'caption', role: 'assistant', stage: 'final', text: 'Nine days.', turn: 1 },
      { type: 'citation', turn: 1, feedback_ids: ['fb1'] },
    ]);
  });
});
