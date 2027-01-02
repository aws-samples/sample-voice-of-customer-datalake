/**
 * @fileoverview The imports this browser remembers (importHistory.ts): outside a workspace under `voc-memory-imports`,
 * as before; inside one under that workspace's own key (8.00.00, D8), so one workspace's imports are never listed, nor
 * polled, in another.
 */
import { afterEach, describe, expect, it } from 'vitest'
import { withMemoryLocalStorage } from '@test/memoryLocalStorage'
import { ACME, JUNIPER } from '@test/workspaceFixtures'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import { readImportHistory, rememberImport } from './importHistory'

const saved = withMemoryLocalStorage()

afterEach(() => { setCurrentWorkspace(null) })

describe('the remembered imports', () => {
  it('outside a workspace: the deployment-wide key, as before', () => {
    rememberImport('imp_1')
    expect([...saved.keys()]).toStrictEqual(['voc-memory-imports'])
    expect(readImportHistory()).toStrictEqual(['imp_1'])
  })

  it("inside a workspace: its own key, never another workspace's list nor the deployment's", () => {
    rememberImport('imp_deployment')
    setCurrentWorkspace(ACME)
    rememberImport('imp_acme')
    expect(saved.get(`voc-memory-imports:${ACME.id}`)).toBe(JSON.stringify(['imp_acme']))
    expect(readImportHistory()).toStrictEqual(['imp_acme'])

    setCurrentWorkspace(JUNIPER)
    expect(readImportHistory()).toStrictEqual([])
    setCurrentWorkspace(null)
    expect(readImportHistory()).toStrictEqual(['imp_deployment'])
  })
})
