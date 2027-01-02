import type { ConverseCommandOutput } from '@aws-sdk/client-bedrock-runtime';
import { EventType, type BaseEvent } from '@ag-ui/core';
import { WorkspaceTokenCapError } from '../../lib/workspace-token-cap.js';
import type { ToolDeps } from '../tools/deps.js';
import { converseSystemText, eventsOfType } from '../tools/test-fixtures.js';

/** How long the late persona's answer takes, and how long a test waits after the cap for anything emitted late. */
const LATE_MS = 20;
const AFTER_MS = 40;

/** A batch of persona calls where one meets the workspace token cap (REVIEW-3 stream-01). */
export interface CappedBatch {
  converse: ToolDeps['converse'];
  /** Each caller's abort signal, by the persona's name (`unnamed` for a call naming none). */
  signals: Map<string, AbortSignal | undefined>;
}

/**
 * A converse where the persona `capped` meets the cap and the persona `late` answers after it, ignoring the abort as a
 * call already under way may; every other call (and `late`) answers `reply(name)`.
 */
export function cappedBatch(capped: string, late: string, unnamed: string,
  reply: (name: string) => ConverseCommandOutput): CappedBatch {
  const signals = new Map<string, AbortSignal | undefined>();
  const converse: ToolDeps['converse'] = async (command, signal) => {
    const name = /You are "([^"]+)"/.exec(converseSystemText(command))?.[1] ?? unnamed;
    signals.set(name, signal);
    await Promise.resolve();
    if (name === capped) throw new WorkspaceTokenCapError();
    if (name === late) await new Promise((resolve) => { setTimeout(resolve, LATE_MS); });
    return reply(name);
  };
  return { converse, signals };
}

/** What the stream holds once the cap ended the run and the late call had time to answer. */
export interface AfterTheCap {
  emittedAfter: number;
  lateCallAborted: boolean | undefined;
  everyCallOneResult: boolean;
  stepsOpen: number;
}

/** Called right after the run rejected at the cap: waits past the late call, then reads `events`. */
export async function afterTheCap(events: BaseEvent[], batch: CappedBatch, late: string): Promise<AfterTheCap> {
  const emitted = events.length;
  await new Promise((resolve) => { setTimeout(resolve, AFTER_MS); });
  const starts = eventsOfType(events, EventType.TOOL_CALL_START).map((start) => start.toolCallId);
  const results = eventsOfType(events, EventType.TOOL_CALL_RESULT).map((result) => result.toolCallId);
  return {
    emittedAfter: events.length - emitted,
    lateCallAborted: batch.signals.get(late)?.aborted,
    everyCallOneResult: starts.every((id) => results.filter((result) => result === id).length === 1),
    stepsOpen: eventsOfType(events, EventType.STEP_STARTED).length - eventsOfType(events, EventType.STEP_FINISHED).length,
  };
}

/** The run ended cleanly at the cap: nothing after it, the late call aborted, one result per call, no step open. */
export const SETTLED: AfterTheCap = { emittedAfter: 0, lateCallAborted: true, everyCallOneResult: true, stepsOpen: 0 };
