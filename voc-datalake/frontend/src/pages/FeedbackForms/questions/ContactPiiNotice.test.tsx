/**
 * @fileoverview The contact question's notice under a redacting forms policy: its link goes where the person can change
 * that policy, inside a workspace its own settings page (every workspace admin opens it), outside one Administration's
 * policies.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import { renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'
import { ACME } from '@test/workspaceFixtures'
import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { setCurrentWorkspace } from '../../../workspace/currentWorkspace'
import { useConfigStore } from '../../../store/configStore'
import { newQuestion } from '../model/defaults'
import ContactPiiNotice from './ContactPiiNotice'
import type { ContactQuestion } from '../model/formsV2'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

function contactQuestion(): ContactQuestion {
  const question = newQuestion('contact_info', 'q_contact')
  if (question.type !== 'contact_info') throw new Error('not a contact question')
  return question
}

function renderNotice() {
  useConfigStore.setState((state) => ({ config: { ...state.config, apiEndpoint: 'https://api.example.com' } }))
  routeFetchApi({ 'GET /settings/sources': () => ({ sources: [], feedback_form_pii: 'redact' }) })
  renderWithQueryClient(<TestRouter><ContactPiiNotice question={contactQuestion()} /></TestRouter>)
}

afterEach(() => {
  setCurrentWorkspace(null)
  resetFetchApi()
})

describe('ContactPiiNotice', () => {
  it("links a workspace's admins to its own settings page, never Administration's tab they cannot open (frontend-20)",
    async () => {
      setCurrentWorkspace(ACME)
      renderNotice()
      expect(await screen.findByRole('link', { name: "Change the forms' personal data policy" }))
        .toHaveAttribute('href', '/workspace-settings')
    })
})
