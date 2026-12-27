/**
 * @fileoverview Agent `ag_1`'s run `run_1` stopped for a person after its persona review ran out of rounds, as
 * `GET /agents/ag_1/runs/run_1` answers it (the server's shape): the Home suites' agent decision card. Plain data, so
 * a spec that mocks `api/client` may import it before its mocks resolve.
 */
export const WAITING_RUN = {
  run_id: 'run_1', agent_id: 'ag_1', status: 'needs_human', finished_at: '2026-10-06T09:30:00Z', actions: ['accept'],
  needs_human: { reason: 'loop_exhausted', node_id: 'review', node_title: 'Persona review', max_rounds: 3, verdicts: [] },
}
