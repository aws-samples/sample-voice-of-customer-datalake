/**
 * @fileoverview "Save to Library" for a filed voice interview (docs/voice-personas.md, the Documents Library of
 * docs/documents-library.md): the `persona_interview` document's markdown becomes a Library item of the project, the
 * way the upload sheet makes one (a pending item and its presigned PUT, the PUT, then `markUploaded`). A failed PUT
 * takes its pending item back. The item is a reference, never evidence: the text keeps its synthetic label. It is
 * linked to the project only where projects can be linked (workspace/projectLinks.ts); elsewhere (a workspace before
 * the projects' switch, whose library refuses a link) it is saved to the library without one.
 *
 * @module pages/ProjectDetail/voice/useSaveInterviewToLibrary
 */
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { libraryApi, libraryKeys, putLibraryFile } from '../../../api/libraryApi'
import { projectsApi } from '../../../api/projectsApi'
import { projectKey } from '../../../api/projectQueryKeys'
import { isLinkRefusedHere, useProjectsLinkable } from '../../../workspace/projectLinks'

const MARKDOWN = 'text/markdown'
const MAX_FILENAME_CHARS = 80

/** `Interview with Ada` → `interview-with-ada.md`. */
function fileNameOf(title: string): string {
  const slug = title.toLowerCase().normalize('NFKD').split(/[^a-z0-9]+/).filter((part) => part !== '').join('-')
  return `${slug.slice(0, MAX_FILENAME_CHARS) || 'persona-interview'}.md`
}

/** The pending item for `file`, linked to the project when `link` and the server takes it; whether it is linked. */
async function createItem(file: File, title: string, projectId: string, link: boolean) {
  const create = (withLink: boolean) => libraryApi.create({
    filename: file.name, content_type: MARKDOWN, bytes: file.size, title, ...(withLink ? { project_id: projectId } : {}),
  })
  if (!link) return { created: await create(false), linked: false }
  try {
    return { created: await create(true), linked: true }
  } catch (error) {
    // The server refused the link here (its config and the SPA's disagree for a while): saved without it, and said.
    if (!isLinkRefusedHere(error)) throw error
    return { created: await create(false), linked: false }
  }
}

async function saveToLibrary(projectId: string, documentId: string, link: boolean,
  readProject: () => ReturnType<typeof projectsApi.getProject>): Promise<boolean> {
  const document = (await readProject()).documents.find((one) => one.document_id === documentId)
  if (document === undefined) throw new Error('The transcript document is not in the project')
  const file = new File([document.content], fileNameOf(document.title), { type: MARKDOWN })
  const { created, linked } = await createItem(file, document.title, projectId, link)
  try {
    await putLibraryFile(created.upload, file)
    await libraryApi.markUploaded(created.item.item_id)
  } catch (error) {
    libraryApi.remove(created.item.item_id).catch((removal: unknown) => { console.warn('Failed to remove a pending library item', removal) })
    throw error
  }
  return linked
}

export function useSaveInterviewToLibrary(projectId: string, documentId: string | null) {
  const queryClient = useQueryClient()
  const link = useProjectsLinkable()
  return useMutation({
    /** Whether the saved item is linked to the project (`linked: false`: saved without one, which the modal says). */
    mutationFn: async (): Promise<{ linked: boolean } | undefined> => {
      if (documentId === null) return undefined
      const linked = await saveToLibrary(projectId, documentId, link, () => queryClient.query({
        queryKey: projectKey(projectId), queryFn: () => projectsApi.getProject(projectId), staleTime: 0,
      }))
      await queryClient.invalidateQueries({ queryKey: libraryKeys.all })
      return { linked }
    },
  })
}
