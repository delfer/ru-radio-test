import assert from 'node:assert/strict';
import { test } from 'node:test';
import { parseProgress, todayKey } from '../app/lib/progress.ts';

const ids = new Set([61, 62, 63]);
const stat = { seen: 3, correct: 2, incorrect: 1, streak: 1, bestStreak: 2, lastAnswered: '2026-09-21T00:10:00Z' };

test('malformed storage cannot prevent a new training session', () => {
  for (const raw of [null, '{', 'null', '[]', '123', '"text"']) {
    assert.deepEqual(parseProgress(raw, ids), { category: 4, stats: {}, daily: {} });
  }
});

test('valid progress survives alongside damaged and unknown entries', () => {
  const saved = {
    category: 2,
    stats: { 61: stat, 62: { ...stat, seen: '3' }, 63: null, 999: stat },
    daily: { '2026-09-21': { answered: 3, correct: 2 }, '2026-09-20': { answered: -1, correct: 5 } },
  };
  assert.deepEqual(parseProgress(JSON.stringify(saved), ids), {
    category: 2, stats: { 61: stat }, daily: { '2026-09-21': { answered: 3, correct: 2 } },
  });
});

test('impossible counters and invalid dates are rejected', () => {
  for (const bad of [
    { seen: 0 }, { seen: 5 }, { correct: -1 }, { incorrect: 1.5 },
    { streak: 3 }, { bestStreak: 3 }, { lastAnswered: 'not a date' },
  ]) {
    assert.deepEqual(parseProgress(JSON.stringify({ stats: { 61: { ...stat, ...bad } } }), ids).stats, {});
  }
  assert.deepEqual(parseProgress(JSON.stringify({ category: 9, daily: {
    '2026-02-30': { answered: 1, correct: 1 },
    '2026-09-21': { answered: 1, correct: 2 },
  } }), ids), { category: 4, stats: {}, daily: {} });
});

test('today follows local midnight, including both sides of UTC', () => {
  const original = process.env.TZ;
  try {
    process.env.TZ = 'Europe/Moscow';
    assert.equal(todayKey(new Date('2026-09-20T21:05:00Z')), '2026-09-21');
    process.env.TZ = 'America/Los_Angeles';
    assert.equal(todayKey(new Date('2026-09-21T00:05:00Z')), '2026-09-20');
  } finally {
    if (original === undefined) delete process.env.TZ;
    else process.env.TZ = original;
  }
});

test('restore preserves progress and rejects damaged or unrelated backups', async () => {
  const { readBackup } = await import('../app/lib/progress.ts');
  const saved = { category: 2, stats: {61: stat}, daily: {'2026-09-21': {answered: 3, correct: 2}} };
  const backup = {format: 'radiozachet:v1', ...saved};
  assert.deepEqual(readBackup(JSON.stringify(backup), ids), saved);
  for (const bad of [saved, {...backup, stats: {61: {}}}, {...backup, daily: null}]) {
    assert.throws(() => readBackup(JSON.stringify(bad), ids));
  }
});
