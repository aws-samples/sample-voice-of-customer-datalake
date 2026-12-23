/** Spec support for the workflow editor: the smallest valid definition (start → end) and its two nodes. */
import { WORKFLOW_SCHEMA_VERSION } from '@stream/assistant/tools/agent-limits'
import type { WorkflowDefinition, WorkflowNode } from '../../api/workflowsApi'

/** The start node every fixture opens with. */
export const START_NODE: WorkflowNode = { id: 'start', type: 'start', position: { x: 0, y: 0 }, data: { title: 'Start', params: {} } }

/** The end node every fixture closes with, finishing the run as completed. */
export const END_NODE: WorkflowNode = { id: 'end', type: 'end', position: { x: 0, y: 280 }, data: { title: 'Done', params: { status: 'completed' } } }

export function emptyDefinition(name: string): WorkflowDefinition {
  return {
    schema: WORKFLOW_SCHEMA_VERSION,
    name,
    nodes: [structuredClone(START_NODE), structuredClone(END_NODE)],
    edges: [{ id: 'e_start__end', source: 'start', target: 'end' }],
    loops: [],
  }
}
