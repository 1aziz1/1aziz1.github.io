import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { groupCustomers } from '../groups.js';

const rows = readFileSync(new URL('./cases.csv', import.meta.url), 'utf8').trim().split(/\r?\n/).slice(1).map(l => l.split(','));

test('the page gives the same groups as the SQL', () => {
  const found = groupCustomers(rows.map(([customer, day, amount]) => ({ customer, day, amount: +amount })), '2026-06-01');
  for (const [customer, , , expected] of rows) {
    assert.equal(found.find(f => f.customer === customer).segment, expected, `customer ${customer}`);
  }
});
