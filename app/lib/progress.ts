export type QuestionStat = {
  seen: number;
  correct: number;
  incorrect: number;
  streak: number;
  bestStreak: number;
  lastAnswered: string;
};
export type Stats = Record<string, QuestionStat>;
export type Daily = Record<string, { answered: number; correct: number }>;

function isRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function isCount(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0;
}

// Read persisted data as untrusted input. Keep valid entries even if a neighbour
// is damaged, so one malformed record cannot break the entire training screen.
export function parseProgress(raw: string | null, questionIds: ReadonlySet<number>) {
  const result: { category: number; stats: Stats; daily: Daily } = { category: 4, stats: {}, daily: {} };
  let saved: unknown;
  try {
    saved = JSON.parse(raw ?? '{}');
  } catch {
    return result;
  }
  if (!isRecord(saved)) return result;
  if (typeof saved.category === 'number' && [1, 2, 3, 4].includes(saved.category)) result.category = saved.category;
  if (isRecord(saved.stats)) {
    for (const [id, entry] of Object.entries(saved.stats)) {
      if (!questionIds.has(Number(id)) || String(Number(id)) !== id || !isRecord(entry)) continue;
      const { seen, correct, incorrect, streak, bestStreak, lastAnswered } = entry;
      if (!isCount(seen) || seen === 0 || !isCount(correct) || !isCount(incorrect)
        || !isCount(streak) || !isCount(bestStreak) || seen !== correct + incorrect
        || streak > bestStreak || bestStreak > correct || typeof lastAnswered !== 'string'
        || !Number.isFinite(Date.parse(lastAnswered))) continue;
      result.stats[id] = { seen, correct, incorrect, streak, bestStreak, lastAnswered };
    }
  }
  if (isRecord(saved.daily)) {
    for (const [day, entry] of Object.entries(saved.daily)) {
      if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || !isRecord(entry)) continue;
      const date = new Date(`${day}T12:00:00Z`);
      if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0, 10) !== day) continue;
      const { answered, correct } = entry;
      if (isCount(answered) && isCount(correct) && correct <= answered) result.daily[day] = { answered, correct };
    }
  }
  return result;
}

export function todayKey(date = new Date()) {
  return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, '0'), String(date.getDate()).padStart(2, '0')].join('-');
}

export function readBackup(raw: string, ids: ReadonlySet<number>) {
  const data = JSON.parse(raw);
  const saved = parseProgress(raw, ids);
  if (data?.format !== 'radiozachet:v1' || saved.category !== data.category
    || !isRecord(data.stats) || !isRecord(data.daily)
    || Object.keys(saved.stats).length !== Object.keys(data.stats).length
    || Object.keys(saved.daily).length !== Object.keys(data.daily).length) {
    throw new Error('Invalid progress backup');
  }
  return saved;
}
