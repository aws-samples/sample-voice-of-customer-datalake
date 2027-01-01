/**
 * The conductor's Query grant on the erased addresses' record names the partition and the attributes the Python
 * record writes and reads (lambda/shared/erased_addresses.py), so neither side can move alone.
 */
import * as fs from 'fs';
import * as path from 'path';
import { describe, expect, it } from 'vitest';
import { ERASED_ADDRESS_ATTRIBUTES, ERASED_ADDRESS_PARTITIONS } from './erased-addresses';

const SOURCE = fs.readFileSync(path.join(__dirname, '..', '..', 'lambda', 'shared', 'erased_addresses.py'), 'utf8');

function pythonTuple(name: string): string[] {
  const match = new RegExp(`^${name}: Final = \\(([^)]*)\\)`, 'm').exec(SOURCE);
  return [...(match?.[1] ?? '').matchAll(/'([^']+)'/g)].map((found) => found[1] ?? '');
}

describe('the erased addresses record grant', () => {
  it('names the partitions the record is put under', () => {
    const prefix = /^PK_PREFIX: Final = '([^']+)'/m.exec(SOURCE)?.[1];
    expect(ERASED_ADDRESS_PARTITIONS).toBe(`${prefix ?? '?'}*`);
  });

  it('reads exactly the key and the fields the record keeps', () => {
    expect([...ERASED_ADDRESS_ATTRIBUTES]).toStrictEqual(['pk', 'sk', ...pythonTuple('FIELDS')]);
  });
});
