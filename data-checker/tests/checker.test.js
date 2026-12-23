import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { PGlite } from '@electric-sql/pglite';
import { guessSeparator, parseCsv, readTable, toNumber, dateShape, profileColumn, checkTable, cleaningSql } from '../checker.js';

const sample = readTable(readFileSync(new URL('../sample.csv', import.meta.url), 'utf8'));
const report = checkTable(sample);
const rowsFor = (column, kind) => report.findings.find(f => f.column === column && f.kind === kind)?.rows.length ?? 0;

test('reads quotes, separators inside quotes and line breaks', () => {
  assert.deepEqual(parseCsv('a,b\n"x, ""y""","1\n2"\n', ','), [['a', 'b'], ['x, "y"', '1\n2']]);
  assert.equal(guessSeparator('a;b;c\n1,5;2;3'), ';');
});

test('understands numbers written in several ways', () => {
  assert.equal(toNumber('1 250,50'), 1250.5);
  assert.equal(toNumber('1,250.50'), 1250.5);
  assert.equal(toNumber('1,250,000'), 1250000);
  assert.equal(toNumber('-3'), -3);
  assert.equal(toNumber('four'), null);
  assert.equal(toNumber('12-03'), null);
});

test('refuses dates that do not exist', () => {
  assert.equal(dateShape('31/02/2026'), null);
  assert.equal(dateShape('28/02/2026').name, 'DD/MM/YYYY');
});

test('keeps codes with a leading zero as text', () => {
  assert.equal(profileColumn('zip', ['01000', '20001', '75002']).type, 'text');
});

test('finds every problem planted in the sample', () => {
  assert.equal(report.repeated.length, 1);
  assert.equal(rowsFor('client', 'missing'), 1);
  assert.equal(rowsFor('city', 'spaces'), 1);
  assert.equal(rowsFor('city', 'spelling'), 2);
  assert.equal(rowsFor('order_date', 'date-format'), 2);
  assert.equal(rowsFor('order_date', 'wrong-type'), 1);
  assert.equal(rowsFor('quantity', 'outlier'), 1);
  assert.equal(rowsFor('unit_price', 'outlier'), 1);
  assert.equal(rowsFor('unit_price', 'wrong-type'), 1);
  assert.equal(rowsFor('phone', 'fake-empty'), 3);
});

test('a clean table has no findings', () => {
  const clean = checkTable(readTable('id,name\n1,Ali\n2,Mona\n3,Sara'));
  assert.equal(clean.findings.length, 0);
  assert.equal(clean.clean, 1);
});

test('the suggested SQL runs on PostgreSQL and really cleans the data', async () => {
  const db = new PGlite();
  const cols = sample.columns.map(c => `"${c}" text`).join(', ');
  await db.exec(`create table raw_data (${cols})`);
  for (const r of sample.rows) await db.query(`insert into raw_data values (${r.map((_, i) => '$' + (i + 1))})`, r);

  // A plain cast of '2026-02-31' stops the whole query, so an impossible date must become NULL.
  await db.exec(cleaningSql(sample, report));
  const { rows } = await db.query(`select * from clean_data order by order_id`);
  assert.equal(rows.length, 14);                                        // the copy is gone
  assert.deepEqual([...new Set(rows.map(r => r.city))].sort(), ['Bizerte', 'Nabeul', 'Sfax', 'Sousse', 'Tunis']);
  const by = id => rows.find(r => Number(r.order_id) === id);
  assert.equal(Number(by(1013).unit_price), 1250);
  assert.equal(by(1009).unit_price, null);
  assert.equal(by(1011).order_date, null);
  assert.equal(by(1003).order_date.toISOString().slice(0, 10), '2026-03-03');
  assert.equal(by(1004).phone, null);
  assert.equal(by(1001).phone, '071000101');
});
