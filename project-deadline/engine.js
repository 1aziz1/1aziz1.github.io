// Project planning engine: critical path + simulation. No page code in here.
// A task is { id, name, low, likely, high, after: [ids] }, with times in working days.

// Put tasks in an order where every task comes after the ones it waits for.
export function inOrder(tasks) {
  const byId = new Map(tasks.map(t => [t.id, t])), done = new Set(), path = new Set(), out = [];
  const visit = t => {
    if (done.has(t.id)) return;
    if (path.has(t.id)) throw new Error(`"${t.name}" is waiting for itself through another task.`);
    path.add(t.id);
    for (const id of t.after) if (byId.has(id)) visit(byId.get(id));
    path.delete(t.id); done.add(t.id); out.push(t);
  };
  tasks.forEach(visit);
  return out;
}

// Critical path method. Forward pass: earliest dates. Backward pass: latest dates.
// Slack = how long a task can slip without moving the end. No slack = critical.
export function schedule(ordered, days) {
  const start = {}, end = {}, latest = {}, slack = {};
  for (const t of ordered) {
    start[t.id] = Math.max(0, ...t.after.map(id => end[id] ?? 0));
    end[t.id] = start[t.id] + days[t.id];
  }
  const finish = Math.max(0, ...Object.values(end));
  for (const t of ordered) latest[t.id] = finish;
  for (const t of [...ordered].reverse()) {
    slack[t.id] = latest[t.id] - end[t.id];
    for (const id of t.after) if (id in latest) latest[id] = Math.min(latest[id], latest[t.id] - days[t.id]);
  }
  return { start, end, slack, finish };
}

// Small random generator with a seed, so the same plan always gives the same answer.
export function random(seed) {
  return () => {
    seed = (seed + 0x6D2B79F5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Triangular distribution: never below low, never above high, most often near likely.
export function draw({ low, likely, high }, u) {
  if (high <= low) return low;
  const turn = (likely - low) / (high - low);
  return u < turn ? low + Math.sqrt(u * (high - low) * (likely - low))
                  : high - Math.sqrt((1 - u) * (high - low) * (high - likely));
}

// Live the project many times, each time with different luck.
export function simulate(tasks, runs = 5000, seed = 7) {
  const ordered = inOrder(tasks), next = random(seed), finishes = new Float64Array(runs), critical = {};
  tasks.forEach(t => { critical[t.id] = 0; });
  for (let r = 0; r < runs; r++) {
    // One number per task in list order, so changing a task does not change the luck of the others.
    const days = {};
    for (const t of tasks) days[t.id] = draw(t, next());
    const s = schedule(ordered, days);
    finishes[r] = s.finish;
    for (const t of tasks) if (s.slack[t.id] < 1e-9) critical[t.id]++;
  }
  for (const id in critical) critical[id] /= runs;
  return { finishes: finishes.sort(), critical };
}

export const chance = (finishes, days) => finishes.filter(f => f <= days + 1e-9).length / finishes.length;
export const quantile = (sorted, q) => sorted[Math.min(sorted.length - 1, Math.floor(q * sorted.length))];

// Which task is worth protecting? Remove its bad surprises (high = likely) and measure the gain.
export function whatHelps(tasks, days, runs = 5000) {
  const base = chance(simulate(tasks, runs).finishes, days);
  return tasks.filter(t => t.high > t.likely)
    .map(t => ({ id: t.id, name: t.name, gain: chance(simulate(tasks.map(x => x === t ? { ...t, high: t.likely } : x), runs).finishes, days) - base }))
    .sort((a, b) => b.gain - a.gain);
}

/* Working days: Monday to Friday. Dates are 'YYYY-MM-DD' text, handled in UTC. */
const toDate = s => new Date(s + 'T00:00:00Z'), toText = d => d.toISOString().slice(0, 10);
const isWork = d => d.getUTCDay() % 6 !== 0;

// The calendar day on which working day number n ends (n = 1 is the first working day).
export function dateOfDay(start, n) {
  const d = toDate(start);
  let left = Math.max(1, Math.ceil(n - 1e-9));
  for (;;) {
    if (isWork(d) && --left === 0) return toText(d);
    d.setUTCDate(d.getUTCDate() + 1);
  }
}

// How many working days there are from start to end, both included.
export function workdaysBetween(start, end) {
  let n = 0;
  for (const d = toDate(start), last = toDate(end); d <= last; d.setUTCDate(d.getUTCDate() + 1)) if (isWork(d)) n++;
  return n;
}
