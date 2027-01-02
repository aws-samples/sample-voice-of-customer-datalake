/** Shared fixtures for the knowledge review's tests. */

export const BASE = '/agents/engineering/knowledge/storefront'

/** A knowledge-pack version as the API lists it, written by the understander agent from one commit. */
export const version = (pkg: string, number: number, status: string) => ({ package: pkg, version: number, status, author: 'understander-1',
  author_kind: 'agent', built_from: 'a'.repeat(40), created_at: '2026-11-16T09:00:00Z' })
