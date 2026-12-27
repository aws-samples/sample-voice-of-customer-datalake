import { describe, expect, it } from 'vitest';
import { CLIENT_TOOLS } from '../../contract.js';
import type { ClientToolDefinition } from '../../types.js';
import { CARD_ONLY_WRITE_TOOLS, planWriteTools } from '../../plan/schema.js';
import { clientToolLookup, fakeContext } from '../test-fixtures.js';
import { MAX_PIN_REPLY_CHARS } from './document-versions.js';

const onDocument = () => fakeContext('project', { projectId: 'proj_1', documentId: 'doc_3' });
const lookup = clientToolLookup();

/** A refusal table's case: `tool` refuses `args` on the document's page, before any card. */
function expectRefused(tool: ClientToolDefinition, args: unknown): void {
  expect(tool.validate(args, onDocument()).ok).toBe(false);
}

describe.each(['restore_document_version', 'update_prototype_pin'])('%s', (name) => {
  it('is a project write, card-only, never a plan step', () => {
    expect({
      inPack: CLIENT_TOOLS.project.some((tool) => tool === name),
      cardOnly: CARD_ONLY_WRITE_TOOLS.some((tool) => tool === name),
      planWrite: planWriteTools('project').some((tool) => tool === name),
    }).toStrictEqual({ inPack: true, cardOnly: true, planWrite: false });
  });
});

describe('restore_document_version', () => {
  const tool = lookup('restore_document_version');

  it('defaults the project and the document to the page', () => {
    expect(tool.validate({ restore_from: 'r2' }, onDocument())).toStrictEqual({
      ok: true, args: { project_id: 'proj_1', document_id: 'doc_3', restore_from: 'r2' },
    });
  });

  it.each([
    ['no version', {}],
    ['an unsafe version id', { restore_from: '../r1' }],
    ['new content beside it', { restore_from: 'r1', content: '# New' }],
  ])('refuses %s', (_label, args) => { expectRefused(tool, args); });

  it('says which version becomes the newest', () => {
    expect(tool.summarize({ project_id: 'p', document_id: 'prd_3', restore_from: 'prd_1' })).toBe(
      'Restore version prd_1 of document prd_3 in project p as its newest version.');
  });
});

describe('update_prototype_pin', () => {
  const tool = lookup('update_prototype_pin');

  it('takes a reply with its text, trimmed', () => {
    expect(tool.validate({ pin_id: 'pin_1', action: 'reply', text: '  Fixed in v4  ' }, onDocument())).toStrictEqual({
      ok: true, args: { project_id: 'proj_1', document_id: 'doc_3', pin_id: 'pin_1', action: 'reply', text: 'Fixed in v4' },
    });
  });

  it.each(['resolve', 'reopen'])('takes %s without text', (action) => {
    expect(tool.validate({ pin_id: 'pin_1', action }, onDocument())).toStrictEqual({
      ok: true, args: { project_id: 'proj_1', document_id: 'doc_3', pin_id: 'pin_1', action },
    });
  });

  it.each([
    ['a reply without text', { pin_id: 'pin_1', action: 'reply' }],
    ['a blank reply', { pin_id: 'pin_1', action: 'reply', text: '   ' }],
    ['a reply past the route\u2019s limit', { pin_id: 'pin_1', action: 'reply', text: 'x'.repeat(MAX_PIN_REPLY_CHARS + 1) }],
    ['text with a resolve', { pin_id: 'pin_1', action: 'resolve', text: 'done' }],
    ['an unknown action', { pin_id: 'pin_1', action: 'delete' }],
    ['no pin', { action: 'resolve' }],
  ])('refuses %s', (_label, args) => { expectRefused(tool, args); });

  it('summarizes the reply it sends, or the move', () => {
    const base = { project_id: 'p', document_id: 'd', pin_id: 'pin_1' };
    expect(tool.summarize({ ...base, action: 'reply', text: 'Fixed' })).toBe("Reply 'Fixed' to pin pin_1 on prototype d.");
    expect(tool.summarize({ ...base, action: 'resolve' })).toBe('Resolve pin pin_1 on prototype d.');
    expect(tool.summarize({ ...base, action: 'reopen' })).toBe('Reopen pin pin_1 on prototype d.');
  });

  it('matches the pin route\u2019s reply limit', () => {
    expect(MAX_PIN_REPLY_CHARS).toBe(2000);
  });
});
