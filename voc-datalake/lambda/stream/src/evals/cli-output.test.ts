/**
 * The command's stdout is its report alone (the Mac's 7.242.00 calibration, 2026-12-03 10:44: `--json` mixed the
 * runtime's log lines with the JSON).
 */
import { describe, expect, it } from 'vitest';
import { reportOnly } from './cli.js';

function sink() {
  const chunks: string[] = [];
  return { chunks, stream: { write: (chunk: string) => { chunks.push(chunk); return true; } } };
}

describe('reportOnly', () => {
  it('sends every other stdout write and console line to stderr, and the report alone to stdout', () => {
    const out = sink();
    const err = sink();
    const quiet = (..._parts: unknown[]): undefined => undefined;
    const con = { log: quiet, info: quiet, debug: quiet, warn: quiet, error: quiet };
    const print = reportOnly(out.stream, err.stream, con);
    out.stream.write('{"_aws":{"CloudWatchMetrics":[]}}\n');
    con.log('Assistant run', 'started');
    con.info('Assistant run rejected: x');
    con.debug('d');
    print('{"surface":"chat"}');
    expect({ out: out.chunks, err: err.chunks }).toStrictEqual({
      out: ['{"surface":"chat"}\n'],
      err: ['{"_aws":{"CloudWatchMetrics":[]}}\n', 'Assistant run started\n', 'Assistant run rejected: x\n', 'd\n'],
    });
  });
});
