/** Drain `stream` to its end, discarding its events: for specs that assert on the mocks a stream calls, not its yields. */
export async function drainStream(stream: AsyncIterable<unknown>): Promise<void> {
  const iterator = stream[Symbol.asyncIterator]();
  while (!(await iterator.next()).done) {
    // each event is discarded
  }
}
