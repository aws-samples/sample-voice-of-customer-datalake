/**
 * The persona export menu's files: the Markdown as the copy gives it, and plain text with the headings, emphasis and
 * quote marks taken out, each named after the persona.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { screen } from '@testing-library/react'
import { openExportMenu } from '@test/export-menu'
import * as fileUtils from '../../utils/file'
import PersonaExportMenu from './PersonaExportMenu'
import type { ProjectPersona } from '../../api/projectTypes'

const PLANNER: ProjectPersona = {
  persona_id: 'persona-2',
  name: 'Example Air Planner',
  tagline: 'Books every trip ahead',
  confidence: 'medium',
  created_at: '2026-11-02T09:00:00Z',
  quotes: [{ text: 'Too many steps' }],
}

const MARKDOWN = '# Example Air Planner\n*Books every trip ahead*\n\n**Confidence:** medium\n\n'
  + '## Representative Quotes\n> "Too many steps"\n'

/** Open the menu, press the download item named `item`, and return the download spy. */
async function download(item: string) {
  const saved = vi.spyOn(fileUtils, 'downloadFile').mockReturnValue(undefined)
  const user = await openExportMenu(<PersonaExportMenu persona={PLANNER} />, 'Export persona')
  await user.click(screen.getByRole('menuitem', { name: item }))
  return saved
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('PersonaExportMenu — files', () => {
  it('downloads the persona as Markdown, named after the persona', async () => {
    const saved = await download('Download as Markdown')
    expect(saved).toHaveBeenCalledWith(MARKDOWN, 'Example_Air_Planner_persona.md', 'text/markdown')
  })

  it('downloads plain text without headings, emphasis or quote marks', async () => {
    const saved = await download('Download as TXT')
    expect(saved).toHaveBeenCalledWith(
      'Example Air Planner\nBooks every trip ahead\n\nConfidence: medium\n\nRepresentative Quotes\n"Too many steps"\n',
      'Example_Air_Planner_persona.txt',
      'text/plain',
    )
  })
})
