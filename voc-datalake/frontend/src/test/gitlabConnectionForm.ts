/**
 * @fileoverview Agents → Connections' add form filled in for GitLab, as the connection rule tests build it: the
 * connection `docs` on the project example-group/web/docs with a fake project access token. Shared by
 * connectionRules.test.ts and connectionInstanceRules.test.ts.
 */
import { EMPTY_CONNECTION_FORM } from '../pages/Agents/connectionRules'
import type { ConnectionForm } from '../pages/Agents/connectionRules'

/** A fake GitLab project access token: its shape only. */
export const GITLAB_TOKEN = `glpat-${'x'.repeat(20)}`

/** The GitLab form for `docs`, with `fields` in place of what it holds. */
export const gitlabForm = (fields: Partial<ConnectionForm>): ConnectionForm => ({
  ...EMPTY_CONNECTION_FORM, host: 'gitlab', connectionId: 'docs', repository: 'example-group/web/docs', token: GITLAB_TOKEN,
  ...fields,
})
