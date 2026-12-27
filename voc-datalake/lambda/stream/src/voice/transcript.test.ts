import { describe, expect, it } from 'vitest';

import { MAX_CAPTION_CHARS, MAX_CITED_IDS } from './protocol.js';
import { Transcript } from './transcript.js';

const AT = '2026-11-21T12:00:00.000Z';
const transcript = () => new Transcript(new Set(['fb1', 'fb2']), () => AT);

describe('Transcript turns', () => {
  it('numbers the turns as the sides alternate and keeps a side\'s words in its turn', () => {
    const talk = transcript();
    expect(talk.userText('Hi')).toStrictEqual({ turn: 1, text: 'Hi' });
    expect(talk.userText('there')).toStrictEqual({ turn: 1, text: 'Hi there' });
    expect(talk.assistantText('Hello.', 'speculative')).toStrictEqual({ turn: 2, text: 'Hello.', cited: [] });
    expect(talk.lastTurn()).toBe(2);
  });

  it('keeps the persona\'s FINAL text, the SPECULATIVE text when it was interrupted before it', () => {
    const talk = transcript();
    talk.assistantText('I was going to say', 'speculative');
    talk.interrupt();
    talk.userText('Wait');
    talk.assistantText('Draft', 'speculative');
    talk.assistantText('Said', 'final');
    expect(talk.take(true).map((turn) => [turn.text, turn.interrupted])).toStrictEqual([
      ['I was going to say', true], ['Wait', false], ['Said', false],
    ]);
  });

  it('moves a written citation to the turn\'s citations, the pack\'s ids only, and never shows it', () => {
    const talk = transcript();
    const said = talk.assistantText('Late again [fb:fb1] and [fb:elsewhere].', 'final');
    expect(said).toStrictEqual({ turn: 1, text: 'Late again and.', cited: ['fb1'] });
    expect(talk.citeTurn(1, ['fb1', 'fb2', 'fb3'])).toStrictEqual(['fb2']);
    expect(talk.take(true)[0]?.feedback_ids).toStrictEqual(['fb1', 'fb2']);
  });

  it('marks a persona turn whose citation call was not made for the cost caps, and no other turn (8.00.00)', () => {
    const talk = transcript();
    talk.userText('Tell me about support.');
    talk.assistantText('Support was kind.', 'final');
    talk.skipCitations(1);
    talk.skipCitations(2);
    expect(talk.take(true)).toStrictEqual([
      { role: 'user', text: 'Tell me about support.', at: AT, interrupted: false, feedback_ids: [] },
      { role: 'assistant', text: 'Support was kind.', at: AT, interrupted: false, feedback_ids: [], citations_skipped: true },
    ]);
  });

  it('never says more than the wire schema takes: a clipped caption with its ellipsis, ten ids at a time', () => {
    const ids = Array.from({ length: 14 }, (_, at) => `fb${at}`);
    const talk = new Transcript(new Set(ids), () => AT);
    const markers = ids.map((id) => `[fb:${id}]`).join(' ');
    const said = talk.assistantText(`${'a'.repeat(5000)} ${markers}`, 'final');
    expect([said?.text.length, said?.text.endsWith('…'), said?.cited.length]).toStrictEqual([MAX_CAPTION_CHARS, true, MAX_CITED_IDS]);
    expect(talk.citeTurn(1, ids)).toStrictEqual(['fb10', 'fb11', 'fb12', 'fb13']);
  });

  it('gives a persona turn\'s text by its number, and cites nothing on the person\'s turn (7.627.00)', () => {
    const talk = transcript();
    talk.userText('Why?');
    talk.assistantText('Because it was late.', 'final');
    expect([talk.turnText(2), talk.turnText(1), talk.turnText(9), talk.citeTurn(1, ['fb1'])]).toStrictEqual([
      'Because it was late.', '', '', []]);
  });

  it('never keeps a tool-shaped string in a turn\'s text (7.627.00)', () => {
    const talk = transcript();
    talk.assistantText('Slow. <tool_use>{"name":"cite"}</tool_use> Very slow. <invoke name="cite"', 'final');
    expect(talk.take(true)[0]?.text).toBe('Slow. Very slow.');
  });
});

describe('Transcript parts', () => {
  it('holds a persona turn whose citation is out back from a part until it settles; the end takes it anyway', () => {
    const talk = transcript();
    talk.userText('Why?');
    talk.assistantText('Because.', 'final');
    talk.expectCitation(2);
    talk.userText('And then?');
    const held = talk.take(false).map((turn) => turn.text);
    talk.citeTurn(2, ['fb1']);
    talk.settle(2);
    const released = talk.take(false).map((turn) => [turn.text, turn.feedback_ids]);
    talk.expectCitation(4);
    talk.assistantText('Then nothing.', 'final');
    expect([held, released, talk.take(true).map((turn) => turn.text)]).toStrictEqual([
      ['Why?'], [['Because.', ['fb1']]], ['And then?', 'Then nothing.']]);
  });

  it('holds a turn with two calls out until both settle, and is settled only then', async () => {
    const talk = transcript();
    talk.userText('Why?');
    talk.assistantText('Because.', 'final');
    talk.expectCitation(2);
    talk.expectCitation(2);
    talk.userText('And then?');
    const done: string[] = [];
    const settled = (async () => {
      await talk.settled();
      done.push('settled');
    })();
    talk.settle(2);
    await Promise.resolve();
    const heldAfterOne = [talk.take(false).map((turn) => turn.text), [...done]];
    talk.settle(2);
    await settled;
    expect([heldAfterOne, talk.take(false).map((turn) => turn.text), done]).toStrictEqual([
      [['Why?'], []], ['Because.'], ['settled']]);
  });

  it('hands each settled turn over once (every turn but the latest), and the rest at the end', () => {
    const talk = transcript();
    talk.userText('One');
    expect(talk.take(false)).toStrictEqual([]);
    talk.assistantText('Two', 'final');
    expect(talk.take(false)).toStrictEqual([{ role: 'user', text: 'One', at: AT, interrupted: false, feedback_ids: [] }]);
    expect(talk.take(false)).toStrictEqual([]);
    expect(talk.take(true).map((turn) => turn.text)).toStrictEqual(['Two']);
  });

  it('keeps at most 400 turns (the person\'s 401st is captioned nowhere)', () => {
    const talk = transcript();
    for (const index of Array.from({ length: 200 }, (_, at) => at)) {
      talk.userText(`Question ${index}`);
      talk.assistantText('Answer', 'final');
    }
    expect(talk.userText('More')).toBeUndefined();
    expect(talk.lastTurn()).toBe(400);
  });
});

describe('Transcript when a FINAL text falls short (L5, 7.71.02)', () => {
  it('keeps both of two SPECULATIVE sentences when the FINAL text covers the first, at the turn\'s close and at the end', () => {
    const talk = transcript();
    talk.assistantText('First.', 'speculative');
    expect(talk.assistantText('Second.', 'speculative')?.text).toBe('First. Second.');
    // The FINAL caption says both: the second's FINAL text may never come.
    expect(talk.assistantText('First.', 'final')?.text).toBe('First. Second.');
    talk.userText('And then?');
    expect(talk.take(false).map((turn) => turn.text)).toStrictEqual(['First. Second.']);
    talk.assistantText('Third.', 'speculative');
    talk.assistantText('Fourth.', 'speculative');
    talk.assistantText('Third.', 'final');
    expect(talk.take(true).map((turn) => turn.text)).toStrictEqual(['And then?', 'Third. Fourth.']);
  });

  it('keeps nothing past the FINAL text of a turn the person spoke over, and one FINAL segment for each', () => {
    const talk = transcript();
    talk.assistantText('One.', 'speculative');
    talk.assistantText('Two.', 'speculative');
    talk.assistantText('One.', 'final');
    talk.assistantText('Two.', 'final');
    talk.userText('Next');
    talk.assistantText('Three.', 'speculative');
    talk.assistantText('Never said.', 'speculative');
    talk.assistantText('Three.', 'final');
    talk.interrupt();
    expect(talk.take(true).map((turn) => turn.text)).toStrictEqual(['One. Two.', 'Next', 'Three.']);
  });
});

describe('Transcript at a rollover', () => {
  it('keeps the persona\'s planned segments its FINAL text did not cover, never those the person spoke over', () => {
    const talk = transcript();
    talk.assistantText('First.', 'speculative');
    talk.assistantText('First.', 'final');
    talk.assistantText('Second.', 'speculative');
    talk.keepPartial();
    talk.userText('Stop');
    talk.assistantText('Never said.', 'speculative');
    talk.interrupt();
    talk.keepPartial();
    expect(talk.take(true).map((turn) => turn.text)).toStrictEqual(['First. Second.', 'Stop', 'Never said.']);
  });
});

describe('Transcript history', () => {
  it('replays the conversation as USER and ASSISTANT text, starting with the person', () => {
    const talk = transcript();
    talk.assistantText('Hello, I am Maria.', 'final');
    talk.userText('Hi Maria');
    talk.assistantText('How can I help?', 'final');
    expect(talk.history()).toStrictEqual([{ role: 'USER', text: 'Hi Maria' }, { role: 'ASSISTANT', text: 'How can I help?' }]);
  });

  it('drops the oldest turns past 200 KB', () => {
    const talk = new Transcript(new Set(), () => AT);
    const long = 'é'.repeat(2000);
    for (const index of Array.from({ length: 60 }, (_, at) => at)) {
      talk.userText(`${index} ${long}`);
      talk.assistantText(long, 'final');
    }
    const history = talk.history();
    expect(history.reduce((bytes, entry) => bytes + Buffer.byteLength(entry.text), 0)).toBeLessThanOrEqual(200 * 1024);
    expect([history.length, history[0]?.role]).toStrictEqual([50, 'USER']);
  });
});
