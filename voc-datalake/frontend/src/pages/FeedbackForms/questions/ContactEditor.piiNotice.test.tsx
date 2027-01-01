/**
 * The contact question's notice (7.122.00, the owner's answer 3): while the forms source (`feedback_form`) redacts
 * in this scope (its own profile's policy, else the scope's default: the server's `feedback_form_pii`, in every
 * reader's answer), the builder says the contact answers will not be kept as typed and links to the source's policy.
 * Everyone who builds a form sees it, not only the scope's editors.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, screen } from '@testing-library/react'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
import { fetchApi, resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { renderWithDraft, sampleForm } from '../test/draftHarness'
import LiveQuestionEditor from '../test/LiveQuestionEditor'
import type { ContactQuestion } from '../model/formsV2'
import { setCurrentWorkspace } from '../../../workspace/currentWorkspace'
import { WORKSPACE_SETTINGS_PATH } from '../../WorkspaceSettings/workspaceSettingsPaths'

const NOTICE = /Contact answers will not be kept as typed/
const SUMMARY_NOTICE = /Contact answers will not be kept: the Feedback form source keeps a summary only/

const OFF = { show: false, required: false }
const ON = { show: true, required: false }

function contact(fields: Partial<ContactQuestion['fields']> = { name: ON, email: ON }): ContactQuestion {
  return {
    id: 'q_contact', type: 'contact_info', headline: { en: 'Where can we reach you?' }, required: false,
    fields: { name: OFF, email: OFF, phone: OFF, company: OFF, ...fields },
  }
}

/** A member's answer (the restricted list), with the forms source's policy as the server computes it, or none. */
function answer(formsPii?: string): void {
  const sources = [{ id: 'feedback_form', label: 'Feedback forms', restricted: false }]
  routeFetchApi({
    'GET /settings/sources': () => (formsPii === undefined ? { sources } : { sources, feedback_form_pii: formsPii }),
  })
}

async function renderContact(question: ContactQuestion = contact()): Promise<void> {
  renderWithDraft(<LiveQuestionEditor id="q_contact" />, sampleForm({ questions: [question] }))
  await screen.findByRole('switch', { name: 'Show Name' })
  // (the workspace scope: no deployment argument, so the current workspace's header, if any)
  await vi.waitFor(() => expect(fetchApi).toHaveBeenCalledWith('/settings/sources', undefined))
  // (the answer's render: a "not shown" is read after it, not before the read resolved)
  await act(async () => { await new Promise((resolve) => { setTimeout(resolve, 20) }) })
}

beforeEach(() => {
  resetFetchApi()
})

afterEach(() => {
  setCurrentWorkspace(null)
})

describe("the contact question's PII notice", () => {
  it('shows to anyone building the form while the forms source redacts, linking to its policy', async () => {
    answer('redact')
    await renderContact()
    const notice = await screen.findByText(NOTICE)
    expect(notice).toHaveTextContent('names are dropped and emails replaced')
    expect(screen.queryByText(SUMMARY_NOTICE)).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: "Change the forms' personal data policy" })).toHaveAttribute('href', '/admin/access/policies')
  })

  it('says the contact answers are not kept at all while the forms source keeps a summary only', async () => {
    answer('summary_only')
    await renderContact()
    expect(await screen.findByText(SUMMARY_NOTICE)).toBeInTheDocument()
    expect(screen.queryByText(NOTICE)).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: "Change the forms' personal data policy" })).toBeInTheDocument()
  })

  it('is not shown while the forms source keeps personal data', async () => {
    answer('allow')
    await renderContact()
    expect(screen.queryByText(NOTICE)).not.toBeInTheDocument()
    expect(screen.queryByText(SUMMARY_NOTICE)).not.toBeInTheDocument()
  })

  it('is not shown when the question asks only for the company', async () => {
    answer('redact')
    await renderContact(contact({ company: ON }))
    expect(screen.queryByText(NOTICE)).not.toBeInTheDocument()
  })

  it('is not shown when the answer names no forms policy (a stored default nobody can read)', async () => {
    answer()
    await renderContact()
    expect(screen.queryByText(NOTICE)).not.toBeInTheDocument()
    expect(screen.queryByText(SUMMARY_NOTICE)).not.toBeInTheDocument()
  })

  it("links to the workspace's own source policies inside a workspace", async () => {
    setCurrentWorkspace({ id: 'ws_1', slug: 'team', name: 'Team', role: 'admin' })
    answer('redact')
    await renderContact()
    expect(await screen.findByText(NOTICE)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: "Change the forms' personal data policy" })).toHaveAttribute('href', WORKSPACE_SETTINGS_PATH)
  })
})
