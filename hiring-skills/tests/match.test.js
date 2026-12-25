import test from 'node:test';
import assert from 'node:assert/strict';
import { fits, countFits, nextSkills } from '../match.js';

test('you fit a job when you know at least 60% of its tools', () => {
  assert.equal(fits([0, 1, 2, 3, 4], new Set([0, 1, 2])), true);
  assert.equal(fits([0, 1, 2, 3, 4], new Set([0, 1])), false);
  assert.equal(fits([0], new Set()), false);
});

test('the next tool is the one that opens the most jobs', () => {
  const jobs = [[0, 1], [0, 1], [0, 2], [3]];
  const next = nextSkills(jobs, new Set([0]), 4);
  assert.deepEqual(next.map(n => [n.skill, n.gain]), [[1, 2], [2, 1], [3, 1]]);
});

test('learning something never closes a job', () => {
  const jobs = [[0, 1, 2], [1, 3], [2, 3, 4], [0]];
  for (let s = 0; s < 5; s++) assert.ok(countFits(jobs, new Set([0, s])) >= countFits(jobs, new Set([0])));
});
