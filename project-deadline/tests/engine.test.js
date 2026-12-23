import test from 'node:test';
import assert from 'node:assert/strict';
import { inOrder, schedule, simulate, draw, random, chance, whatHelps, dateOfDay, workdaysBetween } from '../engine.js';

const t = (id, d, after = [], low = d, high = d) => ({ id, name: id, low, likely: d, high, after });
const fixed = tasks => Object.fromEntries(tasks.map(x => [x.id, x.likely]));

test('finds the critical path of a plan solved by hand', () => {
  // A(3) -> B(4) -> D(2) = 9 days.  A(3) -> C(1) -> D(2) = 6 days, so C can slip 3 days.
  const plan = [t('D', 2, ['B', 'C']), t('A', 3), t('B', 4, ['A']), t('C', 1, ['A'])];
  const s = schedule(inOrder(plan), fixed(plan));
  assert.equal(s.finish, 9);
  assert.deepEqual(s.slack, { A: 0, B: 0, C: 3, D: 0 });
  assert.equal(s.start.D, 7);
});

test('refuses a plan where tasks wait for each other', () => {
  assert.throws(() => inOrder([t('A', 1, ['B']), t('B', 1, ['A'])]), /waiting for itself/);
});

test('random durations stay in range and average (low + likely + high) / 3', () => {
  const next = random(1), task = { low: 2, likely: 3, high: 10 };
  const xs = Array.from({ length: 50000 }, () => draw(task, next()));
  assert.ok(Math.min(...xs) >= 2 && Math.max(...xs) <= 10);
  assert.ok(Math.abs(xs.reduce((a, b) => a + b) / xs.length - 5) < 0.03);
});

test('two parallel tasks: the chance that both are on time is the product', () => {
  // Each is under 5 days half of the time, so both together only a quarter of the time.
  const plan = [t('A', 5, [], 0, 10), t('B', 5, [], 0, 10)];
  assert.ok(Math.abs(chance(simulate(plan, 40000).finishes, 5) - 0.25) < 0.01);
});

test('the same plan always gives the same answer', () => {
  const plan = [t('A', 5, [], 3, 9), t('B', 4, ['A'], 2, 8)];
  assert.deepEqual(simulate(plan, 500).finishes, simulate(plan, 500).finishes);
});

test('protecting a task that never matters gives no gain', () => {
  const plan = [t('Long', 20, [], 15, 30), t('Short', 2, [], 1, 3)];
  const gain = Object.fromEntries(whatHelps(plan, 21, 4000).map(x => [x.id, x.gain]));
  assert.ok(gain.Long > 0.2);
  assert.equal(gain.Short, 0);
});

test('weekends are skipped', () => {
  assert.equal(dateOfDay('2027-01-08', 1), '2027-01-08');      // a Friday
  assert.equal(dateOfDay('2027-01-08', 2), '2027-01-11');      // next Monday
  assert.equal(dateOfDay('2027-01-09', 1), '2027-01-11');      // starting on a Saturday
  assert.equal(workdaysBetween('2027-01-04', '2027-01-17'), 10);
});
