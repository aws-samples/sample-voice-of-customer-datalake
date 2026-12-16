/**
 * @fileoverview (7.607.00) A Registry listing's role card as `GET /agents/engineering/registry` answers it, for the
 * specs of a run's model field (its offer reads each launchable role's `runs_on`).
 */

/** A launchable role's card `id`, run on `runsOn` here, from its bundled template. */
export function launchableRoleCard(id: string, runsOn: 'native' | 'kiro') {
  return {
    kind: 'role', id, base_role: id, title: id, purpose: 'A role.', launchable: true,
    template: { version: 3, label: `${id}@template-3`, digest: 'sha256:b' },
    skill: { source: 'template', label: `${id}@template-3`, connection: null, version: null, provenance: 'template', template_version: 3 },
    model: 'global.anthropic.claude-sonnet-5-5', tools: ['read_file'], harness: 'converse', caps: {}, inputs: [], outputs: [],
    runs_on: runsOn,
  }
}
