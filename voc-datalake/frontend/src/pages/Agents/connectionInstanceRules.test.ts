/**
 * @fileoverview A GitLab connection's instance in the form (8.00.00, G256; connectionRules.ts), as the server checks it
 * (lambda/engineering/connectors/gitlab_instance.py, which also resolves it to public addresses only): the shapes it
 * takes, each shape refused, when the form checks and sends it (a new connection, or one that becomes a GitLab one;
 * never a stored GitLab connection's, whose instance never changes), and the instance a connection answers.
 */
import { describe, it, expect } from 'vitest'
import { DEFAULT_GITLAB_HOST, connectionInstance, parseConnection } from '../../api/engineeringConnectionsApi'
import { EMPTY_CONNECTION_FORM, connectionIssues, connectionRequest, gitlabInstance, instanceEditable } from './connectionRules'
import type { EngineeringConnection } from '../../api/engineeringConnectionsApi'
import type { ConnectionForm } from './connectionRules'

const INSTANCE = 'gitlab.example.com'
// A fake GitLab project access token: its shape only.
const TOKEN = `glpat-${'z'.repeat(20)}`
const gitlabForm = (fields: Partial<ConnectionForm>): ConnectionForm => ({
  ...EMPTY_CONNECTION_FORM, host: 'gitlab', connectionId: 'docs', repository: 'example-group/web/docs', token: TOKEN, ...fields,
})

function connection(fields: Record<string, unknown>): EngineeringConnection {
  const parsed = parseConnection({
    connection_id: 'docs', host: 'gitlab', repository: 'example-group/web/docs', default_branch: 'main', version: 1,
    credential: { kind: 'project_token', set: true, app_id: null, installation_id: null, expires_at: '2027-11-01' },
    ...fields,
  })
  if (parsed === null) throw new Error('fixture connection does not parse')
  return parsed
}

describe('a GitLab instance\'s shape', () => {
  it.each([
    INSTANCE, 'https://gitlab.example.com', 'https://gitlab.example.com/', 'HTTPS://GitLab.Example.COM',
    'gitlab.example.com:443', 'https://gitlab.example.com:443/', 'gitlab.example.com.', '  gitlab.example.com ',
  ])('takes %s', (typed) => {
    expect(gitlabInstance(typed)).toBe(INSTANCE)
  })

  it.each([
    'http://gitlab.example.com', 'ssh://git@gitlab.example.com', 'https://ops@gitlab.example.com',
    'https://ops:secret@gitlab.example.com', 'gitlab.example.com:8443', 'https://gitlab.example.com/group',
    'https://gitlab.example.com/?next=x', 'https://gitlab.example.com/#top', '198.51.100.5', '203.0.113.7', '[::1]',
    'https://[fd00::1]', '2130706433', '0x7f.1', 'gitlab', 'git_lab.example.com', '-gitlab.example.com',
    'gitlab..example.com', 'gitläb.example.com', `${'a'.repeat(64)}.example.com`, `${'a.'.repeat(127)}com`, 'localhost',
    'gitlab.local', 'gitlab.internal', 'gitlab.test', 'gitlab.home.arpa', 'bedrock-runtime.us-east-1.amazonaws.com',
    'abc123.lambda-url.us-east-1.on.aws', 'runtime.us-east-1.kiro.dev', '', 'git lab.example.com',
  ])('refuses %s', (typed) => {
    expect(gitlabInstance(typed)).toBeNull()
  })
})

describe('the instance in the form', () => {
  const github = connection({ host: 'github', repository: 'example-org/docs', gitlab_host: null,
    credential: { kind: 'app', set: true, app_id: '1', installation_id: '2', expires_at: null } })
  const selfManaged = connection({ gitlab_host: INSTANCE })

  it('is named on a new connection, or one that becomes a GitLab one; never on a stored GitLab connection', () => {
    expect([instanceEditable(null), instanceEditable(github), instanceEditable(selfManaged)])
      .toStrictEqual([true, true, false])
  })

  it('is optional, and checked only while it may be named', () => {
    expect(connectionIssues(gitlabForm({ gitlabHost: '' }))).toStrictEqual({})
    expect(connectionIssues(gitlabForm({ gitlabHost: '198.51.100.5' }))).toStrictEqual({ gitlabHost: 'gitlabHost' })
    expect(connectionIssues(gitlabForm({ gitlabHost: 'whatever', token: '' }), selfManaged)).toStrictEqual({})
    // (a GitHub form never checks it: the field is GitLab's)
    expect(connectionIssues({ ...gitlabForm({ gitlabHost: '198.51.100.5' }), host: 'github', repository: 'example-org/docs',
      appId: '1', installationId: '2', privateKey: '' }, github)).toStrictEqual({})
  })

  it('is sent as the server stores it on a new connection, and never on a stored GitLab connection', () => {
    expect(connectionRequest(gitlabForm({ gitlabHost: 'https://GitLab.Example.com/' }))).toStrictEqual({
      host: 'gitlab', repository: 'example-group/web/docs', default_branch: 'main', gitlab_host: INSTANCE,
      credential: { token: TOKEN },
    })
    expect(connectionRequest(gitlabForm({ gitlabHost: '' }))).toStrictEqual({
      host: 'gitlab', repository: 'example-group/web/docs', default_branch: 'main', credential: { token: TOKEN },
    })
    expect(connectionRequest(gitlabForm({ gitlabHost: INSTANCE, token: '' }), selfManaged)).toStrictEqual({
      host: 'gitlab', repository: 'example-group/web/docs', default_branch: 'main',
    })
  })
})

describe('a connection\'s instance', () => {
  it('is its own, gitlab.com when a GitLab answer names none, and none for GitHub', () => {
    expect([connectionInstance(connection({ gitlab_host: INSTANCE })), connectionInstance(connection({})),
      connectionInstance(connection({ host: 'github', repository: 'example-org/docs' }))])
      .toStrictEqual([INSTANCE, DEFAULT_GITLAB_HOST, null])
  })
})
